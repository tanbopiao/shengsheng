<!-- mcp-name: io.github.tanbopiao/shengsheng -->
# 生生 shengsheng · 智能涌现最小内核

> 铭文：**生生之谓易。**——《周易·系辞上》

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
把夜谈的涌现公式做成可运行、可证伪的最小内核：

> **智能涌现 = (结构 × 秩序 × 具身感知 × 符号涌现) × 压力**

## 这是什么

一个约 500 行、纯 Python 标准库的智能体内核，跑在一个 3×12 网格世界里。
四要素各对应一个模块，压力是环境的真实后果。内核自带三组对照实验，
把公式变成三条可证伪断言：

- **A 全要素** → 秩序内化、符号涌现、符号跨情境复用（涌现指数 > 0）
- **B 摘除压力** → 后果为零，秩序不内化、符号不涌现（涌现指数 = 0）
- **C 摘除符号层** → 行为不变但无可复用符号（涌现指数 = 0）

任何一条不成立都如实标注——跑不出的那一档，就是公式的边界。
（第一版一维走廊确实跑挂了断言 1，证伪记录见白皮书第 5 节。）

## 快速开始

```bash
python3 shengsheng.py run                  # 对照实验 + 断言核验
python3 -m unittest discover -s tests -v   # 红蓝自攻 14 项
python3 shengsheng.py serve                # MCP stdio 服务
```

## MCP 接入

`.mcp/server.json` 已按 MCP 规范登记（`io.github.tanbopiao/shengsheng`）。
三个工具：

| 工具 | 说明 |
|---|---|
| `run_experiment` | 跑对照实验（A/B/C），返回三组报告 |
| `comparison_report` | 生成 Markdown 对照实验报告（含断言核验） |
| `kernel_info` | 内核自述：公式、模块与可证伪断言 |

## 文档

- 技术白皮书：[docs/whitepaper.md](docs/whitepaper.md)（公式形式化、模块映射、
  实验结果、第一版证伪记录、边界声明）

## 边界（诚实声明）

这是最小可证伪演示，不声称这就是真实智能；「里面有没有人」是另一个问题，
本内核对此保持沉默。

## 许可

MIT。方法论源自 2026-12-12/13 与用户的夜谈，原创实现，无上游代码血缘。


## FAQ

**What is shengsheng?**
生生 shengsheng · 智能涌现最小内核 (shengsheng) — 把夜谈的涌现公式做成可运行、可证伪的最小内核：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（44 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

## Agent 一键接入

```bash
python3 shengsheng.py run                  # 对照实验 + 断言核验
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
