#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生生（shengsheng）—— 智能涌现最小内核。

铭文：生生之谓易。——《周易·系辞上》

把 2026-12-12/13 夜谈的涌现公式做成可运行、可证伪的最小内核：

    智能涌现 = (结构 × 秩序 × 具身感知 × 符号涌现) × 压力

四要素各自对应内核的一个模块，压力是环境的真实后果。
内核自带一组对照实验，把公式变成可检验的断言：

  A 全要素运行   → 秩序内化、符号涌现、符号跨情境复用（涌现指数 > 0）
  B 摘除压力     → 后果为零，秩序不内化、符号不涌现（涌现指数 = 0）
  C 摘除符号层   → 生存改善但无可复用符号（涌现指数 = 0）

关键设计约定：只有伴随真实后果的行为模式才进入符号层。
没有压力就没有后果，没有后果就没有可命名的模式——
这正是「压力是涌现的乘数项」在内核中的落地，也是断言 1 的机制。

结论可证伪：任何一项系数为零，涌现指数都必须为零。
跑不出的那一档，就是这个公式的边界，如实写进报告。

双形态：CLI（python3 shengsheng.py run）与 MCP stdio（serve）。
纯 Python 标准库，零依赖，随机过程全部显式播种，结果可复现。
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass

__version__ = "0.1.0"

# ---------------------------------------------------------------- 配置

@dataclass
class KernelConfig:
    """内核配置。四要素各有一个开关，用于对照实验。"""
    name: str = "A-full"
    width: int = 12               # 结构：网格宽度
    height: int = 3               # 结构：网格高度
    start: tuple = (1, 0)         # 出生点
    goal: tuple = (1, 11)         # 目标点
    hazards: tuple = ((0, 5), (2, 5), (1, 8))  # 环境中的危险格
    hazard_penalty: float = -5.0  # 压力：危险格后果强度
    goal_reward: float = 10.0
    step_cost: float = -0.1
    max_steps: int = 60
    episodes: int = 300
    alpha: float = 0.7
    gamma: float = 0.9
    epsilon: float = 0.3
    seed: int = 7
    rule_threshold: int = 2       # 秩序：同一格受罚次数达到阈值 → 内化为禁行规则
    symbol_threshold: int = 3     # 符号涌现：同一模式类出现次数阈值
    symbol_min_cells: int = 2     # 且需跨 ≥2 个不同位置（排除单点记忆）
    enable_pressure: bool = True  # 压力开关（B 组摘除）
    enable_symbols: bool = True   # 符号层开关（C 组摘除）


def config_a() -> KernelConfig:
    return KernelConfig(name="A-full")


def config_b() -> KernelConfig:
    c = config_a()
    c.name = "B-no-pressure"
    c.enable_pressure = False
    return c


def config_c() -> KernelConfig:
    c = config_a()
    c.name = "C-no-symbols"
    c.enable_symbols = False
    return c


# ---------------------------------------------------------------- 环境（具身感知）

class GridWorld:
    """二维网格。智能体只有局部感知：站在格上才知道格里有何物。

    具身感知的最小含义：感知来自行动的后果，不发给全局地图。
    """

    def __init__(self, cfg: KernelConfig):
        self.cfg = cfg
        self.reset()

    def reset(self) -> tuple:
        self.pos = self.cfg.start
        self.steps = 0
        return self.pos

    def perceive(self) -> dict:
        """局部感知：只报告脚下。"""
        kind = "goal" if self.pos == self.cfg.goal else (
            "hazard" if self.pos in self.cfg.hazards else "floor")
        return {"cell": self.pos, "kind": kind}

    def step(self, action: tuple):
        cfg = self.cfg
        r, c = self.pos
        nr = max(0, min(cfg.height - 1, r + action[0]))
        nc = max(0, min(cfg.width - 1, c + action[1]))
        self.pos = (nr, nc)
        self.steps += 1
        reward = cfg.step_cost
        done = False
        if self.pos == cfg.goal:
            reward += cfg.goal_reward
            done = True
        elif self.pos in cfg.hazards and cfg.enable_pressure:
            reward += cfg.hazard_penalty
        if self.steps >= cfg.max_steps:
            done = True
        return self.pos, reward, done


# ---------------------------------------------------------------- 秩序（规则内化）

class RuleLayer:
    """真实后果重复出现 → 内化为禁行规则。

    秩序不是硬编码的：它由压力驱动生成。B 组摘除压力后，
    本层永远为空——这是可证伪断言之一。
    """

    def __init__(self, cfg: KernelConfig):
        self.cfg = cfg
        self.penalty_count: dict[tuple, int] = {}
        self.forbidden: set[tuple] = set()

    def observe(self, cell: tuple, punished: bool) -> None:
        if not punished:
            return
        self.penalty_count[cell] = self.penalty_count.get(cell, 0) + 1
        if self.penalty_count[cell] >= self.cfg.rule_threshold:
            self.forbidden.add(cell)

    def filter_actions(self, actions: list[tuple], cell: tuple) -> list[tuple]:
        """禁行格上的动作被规则屏蔽；全屏蔽时放行（生存优先）。"""
        if not self.forbidden:
            return actions
        cfg = self.cfg
        r, c = cell
        safe = []
        for dr, dc in actions:
            nxt = (max(0, min(cfg.height - 1, r + dr)),
                   max(0, min(cfg.width - 1, c + dc)))
            if nxt not in self.forbidden:
                safe.append((dr, dc))
        return safe or actions


# ---------------------------------------------------------------- 符号涌现

class SymbolRegistry:
    """重复且跨情境的行为模式 → 命名为符号；符号可被复用。

    涌现判据（可证伪）：同一模式类出现 ≥ symbol_threshold 次，
    且跨越 ≥ symbol_min_cells 个不同位置，才允许命名。
    命名之后，同类模式在新位置出现 → 记一次「复用」（跨情境泛化）。
    涌现指数 = 复用事件数 / max(1, 符号后事件数)。

    只接受伴随真实后果的模式：调用方仅在受罚或绕行时 observe。
    摘除压力（B 组）后没有任何模式会被记录，符号层必然为空。
    """

    def __init__(self, cfg: KernelConfig):
        self.cfg = cfg
        self.occurrences: dict[str, dict[tuple, int]] = {}  # pattern -> {cell: count}
        self.symbols: dict[str, dict] = {}                  # name -> {pattern, cells}
        self.pattern_to_name: dict[str, str] = {}
        self.reuse_events = 0
        self.post_emergence_events = 0

    def observe(self, pattern: str, cell: tuple) -> None:
        if not self.cfg.enable_symbols:
            return
        occ = self.occurrences.setdefault(pattern, {})
        occ[cell] = occ.get(cell, 0) + 1
        total = sum(occ.values())
        name = self.pattern_to_name.get(pattern)
        if name is None:
            # 涌现判据：次数足够且跨足够多的位置
            if (total >= self.cfg.symbol_threshold
                    and len(occ) >= self.cfg.symbol_min_cells):
                name = f"生生-{len(self.symbols) + 1:02d}-{pattern}"
                self.symbols[name] = {"pattern": pattern, "cells": set(occ)}
                self.pattern_to_name[pattern] = name
                self.post_emergence_events += 1
            return
        # 已涌现：每次再现都是符号后事件；新位置出现记为复用
        self.post_emergence_events += 1
        info = self.symbols[name]
        if cell not in info["cells"]:
            self.reuse_events += 1
            info["cells"].add(cell)

    def emergence_index(self) -> float:
        if self.post_emergence_events <= 0:
            return 0.0
        return round(self.reuse_events / self.post_emergence_events, 4)


# ---------------------------------------------------------------- 内核（结构）

class ShengShengKernel:
    """结构：环境、感知、策略、秩序、符号五个模块的编排。"""

    ACTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))  # 上 下 左 右

    def __init__(self, cfg: KernelConfig):
        self.cfg = cfg
        self.world = GridWorld(cfg)
        self.rules = RuleLayer(cfg)
        self.symbols = SymbolRegistry(cfg)
        self.q: dict[tuple, dict[tuple, float]] = {}
        self.rng = __import__("random").Random(cfg.seed)
        self.stats = {"episodes": 0, "rewards": [], "successes": 0,
                      "hazard_hits": 0}

    # ---- 策略：ε-贪婪，规则层先过滤
    def _qrow(self, cell: tuple) -> dict[tuple, float]:
        return self.q.setdefault(cell, {a: 0.0 for a in self.ACTIONS})

    def _act(self, cell: tuple) -> tuple:
        actions = list(self.ACTIONS)
        actions = self.rules.filter_actions(actions, cell)
        if self.rng.random() < self.cfg.epsilon:
            return self.rng.choice(actions)
        row = self._qrow(cell)
        return max(actions, key=lambda a: row[a])

    # ---- 一个回合
    def run_episode(self) -> dict:
        cfg = self.cfg
        cell = self.world.reset()
        total = 0.0
        while True:
            action = self._act(cell)
            nxt, reward, done = self.world.step(action)
            punished = (nxt in cfg.hazards) and cfg.enable_pressure
            self.rules.observe(nxt, punished)
            # 具身感知：踩到危险格才感知到它（局部感知 + 真实后果）
            if punished:
                self.stats["hazard_hits"] += 1
                # 后果模式：危险遭遇（只在受罚时记录——压力是模式的成因）
                self.symbols.observe("hazard-encounter", nxt)
            # 秩序被使用：目标方向被禁行，改走纵向绕开（绕行模式）
            r, c = cell
            if action[1] == 0 and (r, c + 1) in self.rules.forbidden:
                self.symbols.observe("detour-around-forbidden", cell)
            # Q 学习
            row = self._qrow(cell)
            nrow = self._qrow(nxt)
            best_next = max(nrow.values()) if not done else 0.0
            row[action] += cfg.alpha * (reward + cfg.gamma * best_next - row[action])
            total += reward
            cell = nxt
            if done:
                break
        self.stats["episodes"] += 1
        self.stats["rewards"].append(total)
        if cell == cfg.goal:
            self.stats["successes"] += 1
        return {"reward": total, "cell": cell}

    def run(self) -> dict:
        for _ in range(self.cfg.episodes):
            self.run_episode()
        return self.report()

    # ---- 报告
    def report(self) -> dict:
        rewards = self.stats["rewards"]
        half = len(rewards) // 2
        return {
            "config": self.cfg.name,
            "episodes": self.stats["episodes"],
            "success_rate": round(self.stats["successes"] / max(1, self.stats["episodes"]), 4),
            "avg_reward_first_half": round(sum(rewards[:half]) / max(1, half), 3),
            "avg_reward_second_half": round(sum(rewards[half:]) / max(1, len(rewards) - half), 3),
            "hazard_hits": self.stats["hazard_hits"],
            "rules_internalized": sorted(self.rules.forbidden),
            "symbols": {k: {"pattern": v["pattern"], "cells": sorted(v["cells"])}
                        for k, v in self.symbols.symbols.items()},
            "reuse_events": self.symbols.reuse_events,
            "emergence_index": self.symbols.emergence_index(),
        }


# ---------------------------------------------------------------- 对照实验

def run_all(episodes: int | None = None, seed: int | None = None) -> list[dict]:
    cfgs = [config_a(), config_b(), config_c()]
    reports = []
    for cfg in cfgs:
        if episodes:
            cfg.episodes = episodes
        if seed is not None:
            cfg.seed = seed
        reports.append(ShengShengKernel(cfg).run())
    return reports


def comparison_report(episodes: int | None = None, seed: int | None = None) -> str:
    reports = run_all(episodes, seed)
    lines = [
        "# 生生 · 智能涌现最小内核 —— 对照实验报告",
        "",
        "公式：智能涌现 = (结构 × 秩序 × 具身感知 × 符号涌现) × 压力",
        "",
        "| 组别 | 摘除项 | 成功率 | 后半程均奖 | 内化规则 | 涌现符号 | 复用 | 涌现指数 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in reports:
        ablated = {"A-full": "无（全要素）", "B-no-pressure": "压力",
                   "C-no-symbols": "符号层"}[r["config"]]
        lines.append(
            f"| {r['config']} | {ablated} | {r['success_rate']:.2%} | "
            f"{r['avg_reward_second_half']} | {len(r['rules_internalized'])} | "
            f"{len(r['symbols'])} | {r['reuse_events']} | {r['emergence_index']} |")
    a, b, c = reports
    lines += [
        "",
        "## 可证伪断言核验",
        "",
        f"- 断言 1（压力必要）：B 组涌现指数 = 0 → {'成立' if b['emergence_index'] == 0 else '**不成立**'}",
        f"- 断言 2（符号层必要）：C 组涌现指数 = 0 → {'成立' if c['emergence_index'] == 0 else '**不成立**'}",
        f"- 断言 3（全要素涌现）：A 组涌现指数 > 0 → {'成立' if a['emergence_index'] > 0 else '**不成立**'}",
        "",
        "任何一条不成立，都如实标注——那就是公式的边界。",
        "",
        "（种子固定，结果可复现：`python3 shengsheng.py run`）",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- MCP stdio

def tool_specs() -> list[dict]:
    return [
        {"name": "run_experiment", "description": "跑对照实验（A 全要素 / B 无压力 / C 无符号），返回三组报告",
         "inputSchema": {"type": "object", "properties": {
             "episodes": {"type": "integer"}, "seed": {"type": "integer"}}}},
        {"name": "comparison_report", "description": "生成 Markdown 对照实验报告（含可证伪断言核验）",
         "inputSchema": {"type": "object", "properties": {
             "episodes": {"type": "integer"}, "seed": {"type": "integer"}}}},
        {"name": "kernel_info", "description": "内核自述：公式、模块与可证伪断言",
         "inputSchema": {"type": "object", "properties": {}}},
    ]


def mcp_dispatch(name: str, args: dict) -> str:
    if name == "run_experiment":
        return json.dumps(run_all(args.get("episodes"), args.get("seed")),
                          ensure_ascii=False)
    if name == "comparison_report":
        return comparison_report(args.get("episodes"), args.get("seed"))
    if name == "kernel_info":
        return json.dumps({
            "formula": "智能涌现 = (结构 × 秩序 × 具身感知 × 符号涌现) × 压力",
            "modules": {"结构": "ShengShengKernel 编排", "秩序": "RuleLayer 后果内化",
                        "具身感知": "GridWorld 局部感知", "符号涌现": "SymbolRegistry 跨情境命名与复用",
                        "压力": "hazard_penalty 真实后果"},
            "falsifiable_claims": ["无压力 → 涌现指数为 0", "无符号层 → 涌现指数为 0",
                                   "全要素 → 涌现指数 > 0"],
        }, ensure_ascii=False)
    raise ValueError(f"unknown tool: {name}")


def serve() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = {"jsonrpc": "2.0", "id": req.get("id")}
        method = req.get("method", "")
        try:
            if method == "initialize":
                resp["result"] = {
                    "protocolVersion": req.get("params", {}).get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "shengsheng", "version": __version__,
                                   "title": "生生 · 智能涌现最小内核"},
                }
            elif method == "notifications/initialized":
                continue
            elif method == "tools/list":
                resp["result"] = {"tools": tool_specs()}
            elif method == "tools/call":
                p = req.get("params", {})
                text = mcp_dispatch(p.get("name", ""), p.get("arguments") or {})
                resp["result"] = {"content": [{"type": "text", "text": text}]}
            else:
                resp["error"] = {"code": -32601, "message": f"method not found: {method}"}
        except Exception as exc:  # noqa: BLE001
            resp["error"] = {"code": -32000, "message": str(exc)}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()


# ---------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="shengsheng", description="生生：智能涌现最小内核")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run")
    s.add_argument("--episodes", type=int, default=None)
    s.add_argument("--seed", type=int, default=None)
    s.add_argument("--out", default="")
    s = sub.add_parser("serve")

    args = p.parse_args(argv)
    if args.cmd == "serve":
        serve()
        return 0
    text = comparison_report(args.episodes, args.seed)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"report written: {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
