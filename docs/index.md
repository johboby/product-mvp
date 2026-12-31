# 产品 MVP 定义与验收 · 项目详解

> 产品 MVP 定义与验收交付包：产品 MVP 的定义验收文档 + 可运行的 product_mvp Python 包（产品简报构建、扫描、批处理与报告输出）。

## 项目定位

产品 MVP 定义与验收交付包：产品 MVP 的定义验收文档 + 可运行的 product_mvp Python 包（产品简报构建、扫描、批处理与报告输出）。

## 核心能力

- 产品 MVP 定义与验收文档：范围、口径、验收标准成文
- product_mvp Python 包：简报构建、扫描、批处理、报告输出
- CLI 入口，可直接接入既有流水线
- 顶层 README 参考模板，便于团队复用

## 上手指南

```bash
python -m product_mvp.cli --help
```

定义与验收标准见 `产品MVP定义与验收.html`（浏览器直接打开）。

## 目录说明

| 路径 | 说明 |
|---|---|
| `产品MVP定义与验收.html` | 定义与验收文档（浏览器直接打开） |
| `product_mvp/` | Python 包：简报构建、扫描、批处理与报告输出 |
| `顶层README_参考.md` | 顶层 README 参考 |

## 常见问题

**这个包解决什么问题？**

把「产品 MVP 是什么、做到什么程度算完成」定义清楚并给出可运行的构建/扫描/报告工具，避免口头对齐。

**如何验收？**

按 `产品MVP定义与验收.html` 中的验收条目逐项核对，文档与包行为一一对应。

## 相关仓库

- [glm-rate-pricing-research](https://github.com/johboby/glm-rate-pricing-research)
- [reproducibility-checklist](https://github.com/johboby/reproducibility-checklist)
- [roi-takt-simulator-mvp](https://github.com/johboby/roi-takt-simulator-mvp)

## 支持与交流

- 公众号：揽月界
- 邮箱：samhoclub@163.com
- 微信：cy321one
- 博客：https://johboby.github.io/lanyuejie-blog/
