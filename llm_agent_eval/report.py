"""Writes a round as JSON (for machines and the next baseline) and Markdown (for people)."""
import json
from pathlib import Path


def to_markdown(report: dict, diff: dict | None = None) -> str:
    t = report["totals"]
    lines = [
        f"# Evaluation round `{report['run_id']}`",
        "",
        f"Bot `{report['bot']}` · judge `{report['judge']}` · {report['created_at']}",
        "",
        f"**{t['passed']} of {t['scenarios']} scenarios passed ({t['pass_rate']:.0%}).**",
        "",
        "| Criterion | Passed | Total |",
        "|---|---|---|",
    ]
    for crit, c in report["by_criterion"].items():
        lines.append(f"| {crit} | {c['passed']} | {c['total']} |")

    if diff is not None:
        lines += ["", f"## Against baseline `{diff['baseline']}`", ""]
        lines += [f"- REGRESSION: {s} / {c}" for s, c in diff["regressions"]] or ["- No regressions."]
        lines += [f"- Fixed: {s} / {c}" for s, c in diff["fixes"]]

    lines += ["", "## Scenarios", "", "| Scenario | Persona | Result |", "|---|---|---|"]
    for r in report["results"]:
        lines.append(f"| {r['scenario_id']} | {r['persona']} | {'pass' if r['passed'] else 'FAIL'} |")

    failures = [r for r in report["results"] if not r["passed"]]
    if failures:
        lines += ["", "## Failures"]
    for r in failures:
        lines += ["", f"### {r['scenario_id']}", "", f"Mission: {r['mission']}", ""]
        lines += [f"- **{v['criterion']}**: {v['reason']}" for v in r["verdicts"] if not v["passed"]]
        lines += ["", "```"]
        for e in r["transcript"]:
            extra = "".join(f" [{k}: {e[k]}]" for k in ("kb_id", "tool") if e[k])
            lines += [f"USER: {e['user']}", f"BOT:  {e['bot']}{extra}"]
        lines.append("```")
    return "\n".join(lines) + "\n"


def write(report: dict, out_dir: Path, diff: dict | None = None) -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(report, comparison=diff) if diff is not None else report
    json_path = out_dir / f"{report['run_id']}.json"
    md_path = out_dir / f"{report['run_id']}.md"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    md_path.write_text(to_markdown(report, diff), encoding="utf-8")
    return json_path, md_path
