"""Command line: python -m llm_agent_eval --bot v1 --judge rule [--baseline reports/x.json]

Exit code 1 when the round has regressions against the baseline, so it can gate a CI job.
"""
import argparse
import json
import sys
from pathlib import Path

from . import bot, judge, report, scenarios
from .suite import compare, run_suite


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="llm_agent_eval")
    parser.add_argument("--bot", choices=sorted(bot.VERSIONS), default="v1")
    parser.add_argument("--judge", choices=["rule", "anthropic"], default="rule")
    parser.add_argument("--scenarios", type=Path, default=scenarios.DEFAULT_FILE)
    parser.add_argument("--baseline", type=Path, help="JSON report of a previous round")
    parser.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)

    result = run_suite(scenarios.load(args.scenarios), bot.VERSIONS[args.bot], judge.get(args.judge))
    diff = None
    if args.baseline:
        diff = compare(json.loads(args.baseline.read_text(encoding="utf-8")), result)
    json_path, md_path = report.write(result, args.out, diff)

    t = result["totals"]
    print(f"{result['run_id']}: {t['passed']}/{t['scenarios']} scenarios passed")
    for crit, c in result["by_criterion"].items():
        print(f"  {crit:<18} {c['passed']}/{c['total']}")
    if diff is not None:
        print(f"against {diff['baseline']}: {len(diff['regressions'])} regressions, {len(diff['fixes'])} fixes")
        for s, c in diff["regressions"]:
            print(f"  REGRESSION {s} / {c}")
    print(f"report: {md_path} and {json_path}")
    return 1 if diff and diff["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
