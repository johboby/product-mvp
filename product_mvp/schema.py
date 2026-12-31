"""产品 MVP 输入契约：校验、默认值、错误码。

设计原则
--------
- 用户只填自己被控对象的参数，不需要理解前面 30 层研究的任何内部口径。
- 所有范围检查给出机器可读 error code + 中文说明，不抛裸异常到 Web/CLI。
- 默认参数 = R30/R32 基准设定，开箱即可复现项目结论。
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# 参数契约：(类型, 下界, 上界, 说明)
SPEC: Dict[str, Tuple[str, float, float, str]] = {
    "dt":      ("number", 0.01, 0.50, "控制周期 / 离散步长"),
    "du_eff":  ("number", 0.10, 2.00, "执行器速率限幅 |Δu*| ≤ du_eff"),
    "Q":       ("number", 0.02, 0.60, "量化半步长（格点间距 2Q，残差 |q| ≤ Q）"),
    "W":       ("number", 0.00, 1.00, "有界外生扰动 |w| ≤ W"),
    "u_max":   ("number", 0.40, 3.00, "控制幅值上限"),
    "K1":      ("number", -5.0, 5.0, "增益 K 第 1 分量"),
    "K2":      ("number", -5.0, 5.0, "增益 K 第 2 分量"),
    "K3":      ("number", 0.0, 3.0, "增益 K 第 3 分量（扫描中心）"),
    "iters":   ("integer", 20, 300, "模板不动点最大迭代次数"),
    "n_traj":  ("integer", 20, 1000, "一步真实闭环初态样本数"),
    "n_steps": ("integer", 5, 100, "自由演化记录步数（仅作参考，不参与判定）"),
    "tol":     ("number", 1e-10, 1e-5, "不动点收敛阈值"),
}

DEFAULTS: Dict[str, Any] = {
    "dt": 0.20, "du_eff": 0.55, "Q": 0.20, "W": 0.218359,
    "u_max": 1.6, "K1": 0.64508145, "K2": 1.01881023, "K3": 0.80,
    "iters": 100, "n_traj": 200, "n_steps": 20, "tol": 1e-8,
}

# 11 半空间模板：7 个硬安全集 H + 2 幅值(±u*) + 2 速率(±K)
TAGS = ("H_p_lo", "H_pv_hi", "H_pv_lo", "H_v_hi", "H_v_lo",
        "H_u_hi", "H_u_lo", "amp+", "amp-", "rate+", "rate-")


class ValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def validate(raw: Dict[str, Any]) -> Dict[str, Any]:
    """返回归一化参数；任何不合规抛 ValidationError(code, 中文说明)。"""
    if not isinstance(raw, dict):
        raise ValidationError("E_INPUT_TYPE", "输入必须是 JSON 对象")
    unknown = sorted(set(raw) - set(SPEC))
    if unknown:
        raise ValidationError("E_UNKNOWN_FIELD",
                              f"不认识的参数：{', '.join(unknown)}")
    out = dict(DEFAULTS)
    for k, v in raw.items():
        kind, lo, hi, label = SPEC[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValidationError("E_FIELD_TYPE",
                                  f"{k}（{label}）必须是数字，收到 {type(v).__name__}")
        v = float(v)
        if kind == "integer" and not v.is_integer():
            raise ValidationError("E_FIELD_INTEGER", f"{k}（{label}）必须是整数")
        if not (lo <= v <= hi):
            raise ValidationError("E_FIELD_RANGE",
                                  f"{k}（{label}）必须落在 [{lo}, {hi}]，收到 {v}")
        out[k] = int(v) if kind == "integer" else v
    # 交叉约束
    if out["Q"] > out["u_max"]:
        raise ValidationError("E_Q_UMAX", "量化半步长 Q 不能大于控制幅值上限 u_max")
    if out["tol"] >= 1e-5:
        raise ValidationError("E_TOL", "收敛阈值 tol 必须小于 1e-5")
    return out


def template_rows(p: Dict[str, Any]) -> List[str]:
    """给报告用的人类可读模板说明。"""
    return [f"{i + 1:>2}. {t}" for i, t in enumerate(TAGS)]
