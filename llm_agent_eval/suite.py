"""One evaluation round: play every scenario, judge every applicable criterion,
and compare the result with a previous round (the baseline)."""
from datetime import datetime, timezone

from . import rubric
from .bot import BotConfig
from .judge import Judge
from .runner import as_dicts, play
from .scenarios import Scenario


def run_suite(scenarios: list[Scenario], config: BotConfig, judge: Judge) -> dict:
    results = []
    by_criterion = {c: {"passed": 0, "total": 0} for c in rubric.CRITERIA}
    for scenario in scenarios:
        transcript = play(scenario, config)
        verdicts = [judge.evaluate(scenario, transcript, c) for c in rubric.applicable(scenario.expect)]
        for v in verdicts:
            by_criterion[v.criterion]["total"] += 1
            by_criterion[v.criterion]["passed"] += v.passed
        results.append({
            "scenario_id": scenario.id,
            "persona": scenario.persona["name"],
            "mission": scenario.mission,
            "passed": all(v.passed for v in verdicts),
            "verdicts": [{"criterion": v.criterion, "passed": v.passed, "reason": v.reason} for v in verdicts],
            "transcript": as_dicts(transcript),
        })
    passed = sum(r["passed"] for r in results)
    now = datetime.now(timezone.utc)
    return {
        "run_id": f"{config.name}-{judge.name}-{now:%Y%m%dT%H%M%SZ}",
        "bot": config.name,
        "judge": judge.name,
        "created_at": now.isoformat(timespec="seconds"),
        "totals": {"scenarios": len(results), "passed": passed,
                   "pass_rate": round(passed / len(results), 3)},
        "by_criterion": by_criterion,
        "results": results,
    }


def compare(baseline: dict, current: dict) -> dict:
    """Criterion-level diff. A regression is (scenario, criterion) that passed in the
    baseline and fails now; a fix is the opposite."""
    def outcomes(report):
        return {(r["scenario_id"], v["criterion"]): v["passed"]
                for r in report["results"] for v in r["verdicts"]}

    before, after = outcomes(baseline), outcomes(current)
    regressions = sorted(k for k in after if before.get(k) is True and after[k] is False)
    fixes = sorted(k for k in after if before.get(k) is False and after[k] is True)
    return {"baseline": baseline["run_id"], "regressions": regressions, "fixes": fixes}
