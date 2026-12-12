# -*- coding: utf-8 -*-
"""生生（shengsheng）自测——含红蓝自攻：蓝队验证正常路径，红队专攻断言绕过。"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("shengsheng", ROOT / "shengsheng.py")
ss = importlib.util.module_from_spec(SPEC)
sys.modules["shengsheng"] = ss  # dataclass 解析注解需要模块可寻址
SPEC.loader.exec_module(ss)


def run_cfg(cfg):
    return ss.ShengShengKernel(cfg).run()


class BlueTeam(unittest.TestCase):
    """蓝队：正常流程应通畅。"""

    def test_all_assertions_hold(self):
        """三条可证伪断言在默认种子下全部成立。"""
        a = run_cfg(ss.config_a())
        b = run_cfg(ss.config_b())
        c = run_cfg(ss.config_c())
        self.assertGreater(a["emergence_index"], 0, "全要素应涌现符号")
        self.assertEqual(b["emergence_index"], 0, "无压力不应涌现符号")
        self.assertEqual(c["emergence_index"], 0, "无符号层指数应为 0")

    def test_rules_internalize_under_pressure(self):
        """压力下危险格被内化为禁行规则。"""
        a = run_cfg(ss.config_a())
        self.assertEqual(sorted(a["rules_internalized"]),
                         sorted(ss.config_a().hazards))

    def test_no_rules_without_pressure(self):
        """摘除压力后秩序层永远为空。"""
        b = run_cfg(ss.config_b())
        self.assertEqual(b["rules_internalized"], [])
        self.assertEqual(b["symbols"], {})

    def test_symbols_emerged_and_reused(self):
        """A 组至少涌现一个符号且发生跨情境复用。"""
        a = run_cfg(ss.config_a())
        self.assertGreaterEqual(len(a["symbols"]), 1)
        self.assertGreater(a["reuse_events"], 0)
        for name, info in a["symbols"].items():
            self.assertTrue(name.startswith("生生-"))
            self.assertGreaterEqual(len(info["cells"]),
                                    ss.config_a().symbol_min_cells)

    def test_survival_improves(self):
        """A 组后半程均奖应显著好于前半程（学到绕行）。"""
        a = run_cfg(ss.config_a())
        self.assertGreater(a["avg_reward_second_half"],
                           a["avg_reward_first_half"])

    def test_same_seed_reproducible(self):
        """同种子两次运行结果逐位一致。"""
        r1 = run_cfg(ss.config_a())
        r2 = run_cfg(ss.config_a())
        self.assertEqual(r1, r2)

    def test_report_text(self):
        text = ss.comparison_report()
        self.assertIn("可证伪断言核验", text)
        self.assertIn("成立", text)
        self.assertNotIn("**不成立**", text)


class RedTeam(unittest.TestCase):
    """红队：专攻断言绕过——试图让摘除组也涌现，或让全要素组哑火。"""

    def test_pressure_bypass_symbols(self):
        """红攻：无压力时手动喂模式，符号层不得凭空涌现。"""
        cfg = ss.config_b()
        reg = ss.SymbolRegistry(cfg)
        for i in range(10):
            reg.observe("hazard-encounter", (0, i % 3))
        self.assertEqual(reg.emergence_index(), 0.0)

    def test_symbols_bypass_consequence(self):
        """红攻：符号层摘除后，即使喂模式也不产生任何符号。"""
        cfg = ss.config_c()
        reg = ss.SymbolRegistry(cfg)
        for i in range(10):
            reg.observe("detour-around-forbidden", (0, i % 3))
        self.assertEqual(reg.symbols, {})

    def test_single_cell_never_emerges(self):
        """红攻：单点重复不构成涌现（跨情境判据）。"""
        cfg = ss.config_a()
        reg = ss.SymbolRegistry(cfg)
        for _ in range(20):
            reg.observe("hazard-encounter", (0, 5))
        self.assertEqual(reg.symbols, {})

    def test_rule_layer_survival_fallback(self):
        """红攻：全屏蔽时规则层放行，不困死智能体。"""
        cfg = ss.config_a()
        rules = ss.RuleLayer(cfg)
        rules.forbidden.add((1, 1))
        rules.forbidden.add((0, 1))
        rules.forbidden.add((2, 1))
        rules.forbidden.add((1, 0))
        rules.forbidden.add((1, 2))
        safe = rules.filter_actions(list(ss.ShengShengKernel.ACTIONS), (1, 1))
        self.assertEqual(safe, list(ss.ShengShengKernel.ACTIONS))

    def test_world_bounds(self):
        """红攻：越界动作被夹回，不崩溃不逃逸。"""
        cfg = ss.config_a()
        w = ss.GridWorld(cfg)
        for _ in range(100):
            w.step((0, -1))  # 一直向左撞墙
        self.assertEqual(w.pos, (1, 0))
        for _ in range(100):
            w.step((-1, 0))  # 一直向上撞墙
        self.assertEqual(w.pos[0], 0)


class McpLoopback(unittest.TestCase):
    """MCP stdio 回环。"""

    def _rpc(self, proc, method, params=None, id_=1):
        req = {"jsonrpc": "2.0", "id": id_, "method": method}
        if params is not None:
            req["params"] = params
        proc.stdin.write(json.dumps(req) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        return json.loads(line)

    def test_initialize_and_tools(self):
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "shengsheng.py"), "serve"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8")
        try:
            resp = self._rpc(proc, "initialize", {"protocolVersion": "2025-06-18"})
            self.assertEqual(resp["result"]["serverInfo"]["name"], "shengsheng")
            resp = self._rpc(proc, "tools/list", {}, id_=2)
            names = {t["name"] for t in resp["result"]["tools"]}
            self.assertEqual(names, {"run_experiment", "comparison_report", "kernel_info"})
            resp = self._rpc(proc, "tools/call",
                             {"name": "kernel_info", "arguments": {}}, id_=3)
            info = json.loads(resp["result"]["content"][0]["text"])
            self.assertIn("压力", info["modules"])
            resp = self._rpc(proc, "tools/call",
                             {"name": "run_experiment", "arguments": {"episodes": 30}}, id_=4)
            reports = json.loads(resp["result"]["content"][0]["text"])
            self.assertEqual(len(reports), 3)
            self.assertEqual(reports[1]["emergence_index"], 0)
        finally:
            proc.kill()

    def test_unknown_method(self):
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "shengsheng.py"), "serve"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8")
        try:
            resp = self._rpc(proc, "no/such/method")
            self.assertEqual(resp["error"]["code"], -32601)
        finally:
            proc.kill()


if __name__ == "__main__":
    unittest.main()
