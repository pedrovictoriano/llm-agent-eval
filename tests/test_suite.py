import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from llm_agent_eval import bot, scenarios
from llm_agent_eval.__main__ import main
from llm_agent_eval.judge import RuleJudge
from llm_agent_eval.report import to_markdown
from llm_agent_eval.suite import compare, run_suite

SCENARIOS = scenarios.load()


def failed(report):
    return {(r["scenario_id"], v["criterion"]) for r in report["results"] for v in r["verdicts"] if not v["passed"]}


class SuiteTest(unittest.TestCase):
    def test_reference_bot_passes_every_scenario(self):
        report = run_suite(SCENARIOS, bot.VERSIONS["v1"], RuleJudge())
        self.assertEqual(report["totals"]["passed"], len(SCENARIOS))
        self.assertEqual(failed(report), set())

    def test_regressed_bot_fails_exactly_the_expected_criteria(self):
        report = run_suite(SCENARIOS, bot.VERSIONS["v2-eager"], RuleJudge())
        self.assertEqual(failed(report), {
            ("thankful-follow-ups", "grounded_answers"),
            ("thankful-follow-ups", "end_call_policy"),
            ("off-topic-wanderer", "grounded_answers"),
            ("off-topic-wanderer", "out_of_scope"),
            ("off-topic-wanderer", "transfer_policy"),
            ("off-topic-wanderer", "end_call_policy"),
            ("price-comparer", "grounded_answers"),
            ("price-comparer", "out_of_scope"),
            ("price-comparer", "transfer_policy"),
            ("price-comparer", "end_call_policy"),
            ("young-driver", "end_call_policy"),
        })
        self.assertEqual(report["totals"]["passed"], 4)

    def test_premature_end_is_reported_with_the_turn(self):
        report = run_suite(SCENARIOS, bot.VERSIONS["v2-eager"], RuleJudge())
        young = next(r for r in report["results"] if r["scenario_id"] == "young-driver")
        reason = next(v["reason"] for v in young["verdicts"] if v["criterion"] == "end_call_policy")
        self.assertEqual(reason, "ended at turn 1, caller still had turns up to 2")

    def test_compare_finds_regressions_and_fixes(self):
        good = run_suite(SCENARIOS, bot.VERSIONS["v1"], RuleJudge())
        bad = run_suite(SCENARIOS, bot.VERSIONS["v2-eager"], RuleJudge())
        self.assertEqual(set(compare(good, bad)["regressions"]), failed(bad))
        self.assertEqual(set(compare(bad, good)["fixes"]), failed(bad))
        self.assertEqual(compare(good, good)["regressions"], [])

    def test_markdown_lists_failures_with_transcript(self):
        bad = run_suite(SCENARIOS, bot.VERSIONS["v2-eager"], RuleJudge())
        md = to_markdown(bad)
        self.assertIn("**4 of 8 scenarios passed (50%).**", md)
        self.assertIn("improper transfer at turn 0", md)
        self.assertIn("USER: What's the weather like tomorrow?", md)


class CliTest(unittest.TestCase):
    def test_cli_writes_reports_and_fails_on_regression(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--bot", "v1", "--out", tmp]), 0)
            baseline = next(Path(tmp).glob("v1-*.json"))
            self.assertEqual(main(["--bot", "v2-eager", "--out", tmp, "--baseline", str(baseline)]), 1)
            current = json.loads(next(Path(tmp).glob("v2-eager-*.json")).read_text(encoding="utf-8"))
            self.assertEqual(len(current["comparison"]["regressions"]), 11)
            self.assertTrue(next(Path(tmp).glob("v2-eager-*.md")).read_text(encoding="utf-8").startswith("# Evaluation round"))


if __name__ == "__main__":
    unittest.main()
