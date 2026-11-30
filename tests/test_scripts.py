"""Тесты расчётных скриптов на примерах, посчитанных вручную.

Запуск из корня навыка:  python3 -m unittest discover -s tests -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)

import cohort_analysis as ca  # noqa: E402
import segment_economics as se  # noqa: E402
import market_size as ms  # noqa: E402
import opportunity_score as op  # noqa: E402
import build_team_registry as tr  # noqa: E402


def run_script(name, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, name), *args],
                          capture_output=True, text=True)


class CohortTests(unittest.TestCase):
    def test_retention_and_censoring(self):
        # c1 покупает в январе и феврале, c2 только в январе; срез на конец марта
        rows = [("c1", date(2025, 1, 5), 100.0, ""), ("c2", date(2025, 1, 9), 100.0, ""),
                ("c1", date(2025, 2, 3), 50.0, "")]
        res, lcm = ca.analyse(rows, 3, date(2025, 3, 31))
        jan = ca.month_index(date(2025, 1, 1))
        self.assertEqual(res[jan]["size"], 2)
        self.assertEqual(res[jan]["active"][:3], [2, 1, 0])
        self.assertIsNone(res[jan]["active"][3])  # апрель ещё не наступил: цензура, а не ноль
        self.assertEqual(res[jan]["revenue"][:2], [200.0, 50.0])

    def test_incomplete_last_month_is_excluded(self):
        rows = [("c1", date(2025, 3, 2), 10.0, "")]
        res, lcm = ca.analyse(rows, 1, date(2025, 3, 15))  # март не закрыт
        self.assertNotIn(ca.month_index(date(2025, 3, 1)), res)


class SegmentTests(unittest.TestCase):
    def test_ltv_and_payback_by_hand(self):
        # сегмент A: 2 клиента по 10 месяцев, выручка 1000, себестоимость 300, CAC 100 на клиента, 1 ушёл
        rows = [
            {"id": "1", "seg": "A", "months": 10.0, "rev": 500.0, "cost": 150.0, "cac": 100.0, "churned": True},
            {"id": "2", "seg": "A", "months": 10.0, "rev": 500.0, "cost": 150.0, "cac": 100.0, "churned": False},
        ]
        res = se.compute(rows, horizon=60, min_n=30)[0]
        self.assertAlmostEqual(res["arpa_month"], 50.0)      # 1000 / 20 месяцев
        self.assertAlmostEqual(res["gross_margin"], 0.7)     # (1000 − 300) / 1000
        self.assertAlmostEqual(res["churn_month"], 0.05)     # 1 / 20
        self.assertAlmostEqual(res["ltv"], 50 * 0.7 * 20)    # 1/0.05 = 20 мес., меньше горизонта 60
        self.assertAlmostEqual(res["ltv_cac"], 700 / 100)
        self.assertAlmostEqual(res["profit_to_date"], 1000 - 300 - 200)
        self.assertAlmostEqual(res["payback_months"], 100 / (50 * 0.7))

    def test_profit_share_hidden_when_total_negative(self):
        rows = [{"id": "1", "seg": "A", "months": 1.0, "rev": 10.0, "cost": 50.0, "cac": 0.0, "churned": False}]
        res = se.compute(rows, 60, 1)[0]
        self.assertIsNone(res["profit_share"])


class MarketSizeTests(unittest.TestCase):
    def test_constant_model_multiplies_exactly(self):
        cfg = {"tam": [{"name": "a", "value": 100}, {"name": "b", "value": 10}],
               "sam_filters": [{"name": "s", "value": 0.5}],
               "som_filters": [{"name": "m", "value": 0.1}], "iterations": 50, "seed": 1}
        res = ms.run(cfg)
        self.assertAlmostEqual(res["percentiles"]["tam"]["p50"], 1000)
        self.assertAlmostEqual(res["percentiles"]["sam"]["p50"], 500)
        self.assertAlmostEqual(res["percentiles"]["som"]["p50"], 50)

    def test_capacity_caps_som(self):
        cfg = {"tam": [{"name": "a", "value": 1000}], "som_filters": [{"name": "m", "value": 0.5}],
               "cap": [{"name": "c", "value": 20}], "iterations": 20, "seed": 1}
        res = ms.run(cfg)
        self.assertAlmostEqual(res["percentiles"]["som"]["p50"], 20)
        self.assertTrue(res["cap_binding_at_mode"])

    def test_inactive_factor_has_zero_swing_and_is_reported_separately(self):
        cfg = {"tam": [{"name": "a", "value": 1000}], "som_filters": [{"name": "m", "value": 0.5}],
               "cap": [{"name": "c", "low": 900, "mode": 1000, "high": 1100}], "iterations": 50, "seed": 1}
        res = ms.run(cfg)
        cap_rows = [t for t in res["tornado"] if t["factor"] == "c"]
        self.assertTrue(cap_rows and all(t["swing"] == 0 for t in cap_rows))

    def test_invalid_range_rejected(self):
        with self.assertRaises(ValueError):
            ms.load_model({"tam": [{"name": "x", "low": 5, "mode": 1, "high": 3}]})

    def test_share_outside_unit_interval_rejected(self):
        with self.assertRaises(ValueError):
            ms.load_model({"tam": [{"name": "a", "value": 1}], "sam_filters": [{"name": "s", "value": 1.5}]})


class OpportunityTests(unittest.TestCase):
    def _cfg(self):
        w = {k: v[1] for k, v in op.CRITERIA.items()}
        good = {k: 4 for k in w}
        weak = {k: 2 for k in w}
        return {"weights": w, "opportunities": [
            {"name": "blocked", "scores": {k: 5 for k in w}, "gates": {"legal": False}},
            {"name": "good", "scores": good, "gates": {"legal": True}},
            {"name": "weak", "scores": weak, "gates": {"legal": True}}]}

    def test_gated_option_never_ranks_first(self):
        res = op.run(self._cfg(), trials=200, seed=3)
        eligible = [r for r in res["rows"] if not r["failed_gates"]]
        self.assertEqual(eligible[0]["name"], "good")
        blocked = [r for r in res["rows"] if r["name"] == "blocked"][0]
        self.assertEqual(blocked["failed_gates"], ["legal"])
        self.assertIsNone(blocked["top1_share"])

    def test_score_formula(self):
        w = {"a": 1.0, "b": 1.0}
        self.assertAlmostEqual(op.score({"a": 5, "b": 1}, w), 50.0)

    def test_out_of_range_score_rejected(self):
        cfg = self._cfg()
        cfg["opportunities"][1]["scores"]["profit_pool"] = 7
        with self.assertRaises(ValueError):
            op.run(cfg)


class RegistryTests(unittest.TestCase):
    def test_whole_word_matching(self):
        self.assertFalse(tr.match(["hr"], {"name": "x", "description": "through the pipeline"}))
        self.assertTrue(tr.match(["hr"], {"name": "hr-tools", "description": ""}))

    def test_env_expansion(self):
        os.environ["PROFIT_COMMAND_TEST_DIR"] = "/tmp/x"
        self.assertEqual(tr.expand("%PROFIT_COMMAND_TEST_DIR%/skills"), "/tmp/x/skills")
        self.assertEqual(tr.expand("$PROFIT_COMMAND_TEST_DIR/skills"), "/tmp/x/skills")

    def test_scan_finds_skill_and_reads_frontmatter(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "pricing-tool"))
            with open(os.path.join(d, "pricing-tool", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: pricing-tool\ndescription: tariffs and discounts\n---\n")
            skills = tr.scan([d])
            self.assertEqual([s["name"] for s in skills], ["pricing-tool"])
            self.assertTrue(tr.match(["pricing"], skills[0]))


class DecisionLogTests(unittest.TestCase):
    def test_round_trip_and_close_once(self):
        import decision_log as dl
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "DECISIONS.csv")
            dl.main(["--file", f, "add", "--decision", "Цена", "--context", "маржа", "--lever", "price",
                     "--expected", "P50 +1", "--review", "2999-01-01"])
            dl.main(["--file", f, "close", "--id", "1", "--outcome", "ок", "--verdict", "worked"])
            with self.assertRaises(SystemExit):
                dl.main(["--file", f, "close", "--id", "1", "--outcome", "ещё", "--verdict", "failed"])
            rows = dl.load(f)
            self.assertEqual((rows[0]["status"], rows[0]["verdict"]), ("closed", "worked"))

    def test_rejects_unknown_lever_and_bad_date(self):
        import decision_log as dl
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "D.csv")
            with self.assertRaises(SystemExit):
                dl.main(["--file", f, "add", "--decision", "x", "--context", "x", "--lever", "magic",
                         "--expected", "x", "--review", "2999-01-01"])
            with self.assertRaises(SystemExit):
                dl.main(["--file", f, "add", "--decision", "x", "--context", "x", "--lever", "price",
                         "--expected", "x", "--review", "завтра"])


class LedgerAndReviewTests(unittest.TestCase):
    def test_ledger_flags_missing_source_and_stale_entries(self):
        import ledger as lg
        rows = [{"id": "1", "claim": "x", "value": "1", "source": "", "retrieved": "2026-01-01", "confidence": "B"},
                {"id": "2", "claim": "y", "value": "2", "source": "s", "retrieved": "2026-11-20", "confidence": "A"}]
        found = lg.problems(rows, date(2026, 11, 23), 180)
        ids = [rid for rid, _ in found]
        self.assertIn("1", ids)  # источник не указан и данные старше 180 дней
        self.assertNotIn("2", ids)

    def test_ledger_rejects_entry_without_source(self):
        import ledger as lg
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                lg.main(["--file", os.path.join(d, "l.csv"), "add", "--claim", "c", "--value", "1",
                         "--source", " ", "--retrieved", "2026-01-01", "--confidence", "B"])

    def test_weekly_review_lists_due_decisions(self):
        import weekly_review as wr
        decisions = [{"id": "1", "decision": "Цена", "expected_effect": "P50 +1", "review_date": "2026-11-01",
                      "status": "open", "verdict": ""},
                     {"id": "2", "decision": "Найм", "expected_effect": "x", "review_date": "2027-06-01",
                      "status": "open", "verdict": ""}]
        text = wr.build(decisions, [], date(2026, 11, 23))
        self.assertIn("#1 Цена", text)
        self.assertNotIn("#2 Найм", text.split("## Решения")[0])


class CliSmokeTests(unittest.TestCase):
    def test_example_configs_are_valid_json(self):
        for script in ("market_size.py", "opportunity_score.py"):
            p = run_script(script, "--example")
            self.assertEqual(p.returncode, 0, p.stderr)
            json.loads(p.stdout)

    def test_market_size_example_runs(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = os.path.join(d, "cfg.json")
            with open(cfg, "w", encoding="utf-8") as fh:
                fh.write(run_script("market_size.py", "--example").stdout)
            p = run_script("market_size.py", "--config", cfg, "--iterations", "500")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("TAM", p.stdout)


if __name__ == "__main__":
    unittest.main()
