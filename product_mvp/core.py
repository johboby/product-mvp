"""产品 MVP 分析引擎：量化控制回路速率约束体检。

自包含：只依赖 numpy + 标准库，vendored 一份 3D H-rep 多面体顶点枚举
（源自研究链 R23/R29 的 Cell，避免产品包依赖其他层的模块级全局量）。
不跑 SDP、不扫描 W_sdp、不产出形式化证书。

核心结论（研究链已验证，作为产品的判定依据）
------------------------------------------
1. 换 dt/Q 必须整体重算动力学；Ap = A_A − outer(B_DU,e3) 与 K 解析无关。
2. F(rate) 是「一步后」在 rate 法向上的 sound 支撑上界；
   可比的是一步真实 |KV·y'|，不是多步自由演化峰值。
3. 「上界 > du_eff 不能反推真实违反」不是普遍规律（R32：8/12），
   所以产品必须同时算上界与一步真实闭环，再分档判定。
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    from .schema import TAGS, SPEC, DEFAULTS, validate
except ImportError:  # 直接运行 python core.py
    from schema import TAGS, SPEC, DEFAULTS, validate

# 硬安全集 H 的 7 个半空间（位置-速度耦合形状参数固定）
_H7 = [
    (np.array([-1.0, 0.0, 0.0]), 2.0),
    (np.array([1.0, 0.35, 0.0]), 2.6),
    (np.array([1.0, -0.35, 0.0]), 2.6),
    (np.array([0.0, 1.0, 0.0]), 2.6),
    (np.array([0.0, -1.0, 0.0]), 2.6),
    (np.array([0.0, 0.0, 1.0]), 1.6),
    (np.array([0.0, 0.0, -1.0]), 1.6),
]
SEED = 3202
VOL_SEED = 29
N_VOL = 200000
VBOX = (6.0) * (6.0) * (4.0)   # 采样盒体积，与 R29 口径一致
_BOX = None
K3_SCAN_OFFSETS = (-0.4, -0.22, 0.0, 0.1, 0.2, 0.4)


class Cell:
    """H-rep 凸多面体 {A y ≤ b}，3D 三平面交点批量枚举。"""
    __slots__ = ("A", "b", "_V")

    def __init__(self, A: np.ndarray, b: np.ndarray):
        self.A = np.asarray(A, float)
        self.b = np.asarray(b, float).ravel()
        self._V: Optional[np.ndarray] = None

    def vertices(self, tol: float = 1e-9) -> np.ndarray:
        if self._V is not None:
            return self._V
        A, b = self.A, self.b
        n = len(b)
        if n < 3:
            self._V = np.zeros((0, 3))
            return self._V
        idx = np.asarray(list(itertools.combinations(range(n), 3)), int)
        M, rhs = A[idx], b[idx]
        good = np.abs(np.linalg.det(M)) > 1e-10
        if not good.any():
            self._V = np.zeros((0, 3))
            return self._V
        try:
            V = np.linalg.solve(M[good], rhs[good][..., None]).squeeze(-1)
        except np.linalg.LinAlgError:
            self._V = np.zeros((0, 3))
            return self._V
        V = V[np.all(V @ A.T <= b + tol, axis=1)]
        if len(V) == 0:
            self._V = np.zeros((0, 3))
            return self._V
        _, uniq = np.unique(np.round(V, 8), axis=0, return_index=True)
        self._V = V[np.sort(uniq)]
        return self._V


def _box() -> np.ndarray:
    global _BOX
    if _BOX is None:
        rng = np.random.default_rng(VOL_SEED)
        _BOX = rng.uniform([-2.0, -2.6, -1.6], [4.0, 2.6, 1.6],
                           size=(N_VOL, 3))
    return _BOX


def grid(Q: float, u_max: float) -> np.ndarray:
    """量化格点：间距 2Q，覆盖 [−u_max, u_max]，|q| ≤ Q。"""
    return np.round(np.arange(-u_max, u_max + Q, 2 * Q), 6)


def dynamics(p: Dict[str, Any], K: np.ndarray) -> Dict[str, Any]:
    dt, Q = p["dt"], p["Q"]
    s = 1.0 if Q > 0 else 0.0
    A_A = np.array([[1.0, dt, dt * dt],
                    [0.0, 1.0, dt],
                    [0.0, 0.0, 1.0]])
    B_DU = np.array([[dt * dt], [dt], [1.0]])
    B_d = np.array([[dt * dt, dt * dt * s],
                    [dt, dt * s],
                    [0.0, s]])
    G, H = B_d[:, 0].copy(), B_d[:, 1].copy()
    KV = K.ravel()
    UV = (np.array([0.0, 0.0, 1.0]) - KV).ravel()
    A_c = A_A - B_DU @ K
    Ap = A_c - np.outer(H, UV)
    Ap_analytic = A_A - np.outer(B_DU, np.array([0.0, 0.0, 1.0]))
    return {"A_A": A_A, "B_DU": B_DU, "B_d": B_d, "G": G, "H": H,
            "KV": KV, "UV": UV, "K": K, "A_c": A_c, "Ap": Ap,
            "Ap_analytic": Ap_analytic, "GRID": grid(Q, p["u_max"]),
            "dt": dt, "Q": Q, "W": p["W"], "du_eff": p["du_eff"],
            "u_max": p["u_max"]}


def template(p: Dict[str, Any], dyn: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
    A = np.vstack([x[0] for x in _H7]
                  + [-dyn["UV"], dyn["UV"], -dyn["KV"], dyn["KV"]])
    B = np.asarray([x[1] for x in _H7]
                   + [p["u_max"], p["u_max"], p["du_eff"], p["du_eff"]], float)
    return A, B


def clip_to_slab(cell: Cell, c: float, Q: float, UV: np.ndarray) -> Optional[Cell]:
    A2 = np.vstack([cell.A, -UV.reshape(1, 3), UV.reshape(1, 3)])
    b2 = np.concatenate([cell.b, [-(c - Q) + 1e-12, (c + Q) - 1e-12]])
    out = Cell(A2, b2)
    return out if len(out.vertices()) > 0 else None


def one_step_sup(dyn: Dict[str, Any], A: np.ndarray,
                 beta: np.ndarray) -> np.ndarray:
    """F(β)：11 个模板法向上的 sound 一步支撑上界。"""
    C = Cell(A.copy(), beta.copy())
    if len(C.vertices()) == 0:
        return np.full(11, -1e18)
    sup = np.full(11, -1e18)
    for c in dyn["GRID"]:
        sub = clip_to_slab(C, float(c), dyn["Q"], dyn["UV"])
        if sub is None:
            continue
        V = sub.vertices()
        if len(V) == 0:
            continue
        Vp = (dyn["Ap"] @ V.T).T + dyn["H"] * float(c)
        for w in (-dyn["W"], dyn["W"]):
            sup = np.maximum(sup, ((Vp + dyn["G"] * w) @ A.T).max(axis=0))
    return sup


def fixpoint(p: Dict[str, Any], dyn: Dict[str, Any], A: np.ndarray,
             B: np.ndarray) -> Dict[str, Any]:
    """β ← clip(F(β), 0, cap) 的模板不动点（数值启发式）。"""
    cap = B.copy()
    beta = cap.copy()
    status, d = "maxiter", 1e9
    for k in range(p["iters"]):
        sup = one_step_sup(dyn, A, beta)
        nb = np.minimum(np.maximum(sup, 0.0), cap)
        d = float(np.max(np.abs(nb - beta)))
        beta = nb
        if d < p["tol"]:
            status = "converged"
            break
    clipped = [TAGS[i] for i in range(11) if sup[i] > cap[i] + 1e-8]
    C = Cell(A.copy(), beta)
    V = C.vertices()
    vol = float(np.mean(np.all(_box() @ A.T <= beta + 1e-9,
                              axis=1))) * VBOX
    return {"beta": beta, "sup": sup, "status": status,
            "iterations": k + 1, "last_delta": d,
            "clipped": clipped,
            "cap_closed": not clipped,
            "clipped_rate": any("rate" in t for t in clipped),
            "sup_rate_max": float(max(sup[9], sup[10])),
            "volume_3d": round(vol, 4)}


def true_one_step(p: Dict[str, Any], dyn: Dict[str, Any], A: np.ndarray,
                  beta: np.ndarray) -> Dict[str, Any]:
    """确定性锯齿 + 两个 w 端点的一步真实闭环，与 sound 上界口径对齐。

    物理一致初态：从 β 域顶点采样，把 u_prev 吸附到量化格点，
    再按 A·y ≤ β 重新筛选（R32 自查第三条，避免伪造假违例）。
    """
    rng = np.random.default_rng(SEED)
    C = Cell(A.copy(), beta.copy())
    V = C.vertices()
    if len(V) == 0:
        return {"physical_init_empty": True, "n_physical_init": 0}
    idx = rng.integers(0, len(V), size=p["n_traj"])
    Y = V[idx].copy()
    Y[:, 2] = dyn["GRID"][np.argmin(
        np.abs(dyn["GRID"][None, :] - Y[:, 2:3]), axis=1)]
    Y = Y[np.all(Y @ A.T <= beta + 1e-9, axis=1)]
    n = len(Y)
    if n == 0:
        return {"physical_init_empty": True, "n_physical_init": 0}
    us0 = Y @ dyn["UV"]
    u0 = np.clip(2 * dyn["Q"] * np.round(us0 / (2 * dyn["Q"])),
                 -dyn["u_max"], dyn["u_max"])
    q0 = u0 - us0
    one = []
    for ws in (-1.0, 1.0):
        Yp = (Y @ dyn["A_c"].T
              + np.outer(np.full(n, dyn["W"] * ws), dyn["G"])
              + np.outer(q0, dyn["H"]))
        one.append(float(np.max(np.abs(Yp @ dyn["KV"]))))
    peak = max(one)

    # 多步自由演化只作参考：模板已不再一步不变之后的行为，不参与判定
    Yf, peaks = Y.copy(), []
    for _ in range(p["n_steps"]):
        us = Yf @ dyn["UV"]
        u = np.clip(2 * dyn["Q"] * np.round(us / (2 * dyn["Q"])),
                    -dyn["u_max"], dyn["u_max"])
        q = u - us
        w = dyn["W"] * rng.choice([-1.0, 1.0], size=n)
        peaks.append(float(np.max(np.abs(Yf @ dyn["KV"]))))
        Yf = (Yf @ dyn["A_c"].T + np.outer(w, dyn["G"])
              + np.outer(q, dyn["H"]))
    return {"physical_init_empty": False, "n_physical_init": n,
            "one_step_true_ky_peak": round(peak, 6),
            "multi_step_free_ky_peak": round(max(peaks), 6),
            "n_rate_violation_steps": int(sum(1 for x in peaks
                                              if x > dyn["du_eff"] + 1e-9)),
            "seed": SEED, "n_steps": p["n_steps"]}


def decide(p: Dict[str, Any], fp: Dict[str, Any],
           cl: Dict[str, Any]) -> Dict[str, Any]:
    """产品判定：四档 + 建议动作。"""
    ub = fp["sup_rate_max"]
    du = p["du_eff"]
    if cl.get("physical_init_empty", True):
        return {"verdict": "RECALIBRATE", "severity": "info",
                "title": "需重新标定",
                "reason": "格点吸附后没有物理一致初态落在模板域内，"
                          "上界与真实闭环都无从比较。",
                "actions": ["检查 u_max / Q / du_eff 是否互相矛盾",
                            "放宽模板或改用实测可达初态分布"]}
    true = cl["one_step_true_ky_peak"]
    sound = true <= ub + 1e-6
    if ub <= du + 1e-9:
        return {"verdict": "PASS", "severity": "ok",
                "title": "上界保证成立",
                "reason": f"一步 sound 上界 {ub:.4f} ≤ du_eff {du:.4f}，"
                          "模板在该参数点一步不变；一步真实峰值也在其下。",
                "actions": ["可作为离线体检的通过记录",
                            "换参数或接入实测数据后需重跑"]}
    if true > du + 1e-9:
        return {"verdict": "VIOLATION", "severity": "critical",
                "title": "速率约束确实不成立",
                "reason": f"上界 {ub:.4f} 与一步真实峰值 {true:.4f} "
                          f"都超过 du_eff {du:.4f}；这不是外逼近保守性，"
                          "而是该参数点下的真实越界。",
                "actions": _improvement_actions(p)}
    return {"verdict": "REVIEW", "severity": "warn",
            "title": "外逼近保守性，需复核",
            "reason": f"上界 {ub:.4f} > du_eff {du:.4f}，但一步真实 "
                      f"{true:.4f} 未越限且 soundness 成立；"
                      "超界来自方向集/模板外逼近，不是物理违反。",
            "actions": ["加密方向集或换模板后重跑",
                        "若需放行结论，补实测标定与硬件在环验证"]}


def _improvement_actions(p: Dict[str, Any]) -> List[str]:
    """按 R32 参数敏感度给出可操作方向（不承诺改善幅度）。"""
    out = []
    if p["dt"] > 0.10:
        out.append(f"缩短控制周期（当前 dt={p['dt']}）：R32 中 dt=0.30 触发真实越界")
    if p["W"] > 0.20:
        out.append(f"收紧扰动界（当前 W={p['W']}）：W=0.50 在 R32 中触发真实越界")
    if p["Q"] > 0.20:
        out.append(f"细化量化步长（当前 Q={p['Q']}）：Q=0.40 在 R32 中触发真实越界")
    if p["du_eff"] < 0.55:
        out.append(f"评估速率预算（当前 du_eff={p['du_eff']}）：紧限幅更易真实越界")
    out.append("或换增益 K3 扫描找闭合窗口（注意 Ap 与 K 无关，"
               "闭合只来自约束法向旋转，不是动力学改善）")
    return out


def analyze(raw: Dict[str, Any], include_k3_scan: bool = True) -> Dict[str, Any]:
    """单一产品入口：原始输入 → 完整可序列化结果。

    include_k3_scan=False 用于批量扫描：跳过 K3 邻域的 6 次不动点，
    约 4 倍加速；此时 evidence 不含 k3_scan / n_closed_windows 两项，
    报告须标注「扫描模式」。默认 True 完全兼容 0.1.0 的 digest 与 API。
    """
    t0 = time.time()
    p = validate(raw)
    K = np.array([[p["K1"], p["K2"], p["K3"]]])
    dyn = dynamics(p, K)
    A, B = template(p, dyn)
    fp = fixpoint(p, dyn, A, B)
    cl = true_one_step(p, dyn, A, fp["beta"])
    d = decide(p, fp, cl)

    wins = None
    if include_k3_scan:
        # K3 邻域扫描：找该参数点附近是否存在 cap 闭合窗口
        wins = []
        for off in K3_SCAN_OFFSETS:
            k3 = max(0.0, p["K3"] + off)
            dk = dynamics(p, np.array([[p["K1"], p["K2"], k3]]))
            Ak, Bk = template(p, dk)
            fk = fixpoint(p, dk, Ak, Bk)
            wins.append({"k3": round(k3, 4), "cap_closed": fk["cap_closed"],
                         "sup_rate_max": round(fk["sup_rate_max"], 6),
                         "volume": fk["volume_3d"]})

    evidence = {
        "ap_invariant_with_K": bool(np.allclose(
            dyn["Ap"], dyn["Ap_analytic"], atol=1e-12)),
        "ap_max_abs_diff": round(float(np.max(
            np.abs(dyn["Ap"] - dyn["Ap_analytic"]))), 12),
        "nu": len(dyn["GRID"]),
        "soundness_holds": (not cl.get("physical_init_empty", True)
                            and cl["one_step_true_ky_peak"]
                            <= fp["sup_rate_max"] + 1e-6),
        "sup_rate_max": round(fp["sup_rate_max"], 6),
        "one_step_true_ky_peak": cl.get("one_step_true_ky_peak"),
        "multi_step_free_ky_peak": cl.get("multi_step_free_ky_peak"),
        "clipped": fp["clipped"], "clipped_rate": fp["clipped_rate"],
        "cap_closed": fp["cap_closed"],
        "fixpoint_status": fp["status"],
        "fixpoint_iterations": fp["iterations"],
        "fixpoint_last_delta": fp["last_delta"],
        "volume_3d": fp["volume_3d"],
        "n_physical_init": cl.get("n_physical_init", 0),
        "beta": [round(float(x), 6) for x in fp["beta"]],
    }
    if include_k3_scan:
        evidence["k3_scan"] = wins
        evidence["n_closed_windows"] = sum(x["cap_closed"] for x in wins)
    else:
        evidence["k3_scan"] = None
        evidence["n_closed_windows"] = None

    payload = {
        "product": "量化控制回路速率约束体检 MVP",
        "version": "0.2.0",
        "params": p,
        "verdict": d,
        "evidence": evidence,
        "scan_mode": not include_k3_scan,
        "disclaimer": (
            "本结果是离线数值体检，不是形式化证明或安全认证材料。"
            "参数为用户输入的工程设定，未做实测标定；w 为合成 ±W 端点；"
            "闭环为数值仿真、非硬件在环；不动点是 H-rep 模板下的数值启发式。"),
        "elapsed_s": round(time.time() - t0, 2),
    }
    payload["digest"] = hashlib.sha256(json.dumps(
        {k: payload[k] for k in ("params", "verdict", "evidence")},
        ensure_ascii=False, sort_keys=True, default=str
    ).encode()).hexdigest()[:16]
    return payload


if __name__ == "__main__":
    print(json.dumps(analyze({}), ensure_ascii=False, indent=2))
