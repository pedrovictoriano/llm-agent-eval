# llm-agent-eval

Regression testing for a conversational AI agent, with personas, missions, a rubric and an LLM-as-judge.

A customer service bot can pass a quick manual check and still break in ways that only show up across many conversations: it transfers to a human when it does not know the answer, it hangs up when the caller says "thanks" in the middle of a question, it invents an answer for something outside its scope. This repository runs the same set of scripted conversations against two versions of a bot, grades each conversation against a written rubric, and reports which criteria regressed.

Everything here is fictional: the bot answers FAQ questions for an invented car rental company, and the knowledge base is made up for the demo.

## How it works

```
scenarios/scenarios.json   persona + mission + scripted user turns + expected behaviour
        │
        ▼
runner.play()              sends each turn to the bot, records text, tool call and grounding id
        │
        ▼
judge.evaluate()           grades one rubric criterion at a time  ──  RuleJudge (offline, deterministic)
        │                                                          └─ AnthropicJudge (LLM-as-judge, optional)
        ▼
suite.run_suite()          one round: verdicts per scenario and per criterion
suite.compare()            diff against a baseline round: regressions and fixes
report.write()             reports/<run_id>.json and .md
```

- **Bot** (`llm_agent_eval/bot.py`): a deterministic stand-in for an LLM agent, so the suite runs offline. It answers only from the knowledge base, declines out-of-scope questions, transfers when the caller asks for a person and ends the call on goodbye. Version `v2-eager` simulates a typical regression after a prompt change: it transfers whenever it finds no answer and ends the call as soon as the caller says "thanks".
- **Scenarios** (`scenarios/scenarios.json`): 8 personas (thankful caller, off-topic wanderer, terse caller, frustrated caller who never asks for a human, and so on), each with a mission and the expected behaviour per turn.
- **Rubric** (`llm_agent_eval/rubric.py`): four criteria, written once and used by both judges.
  - `grounded_answers`: each expected question was answered from the right knowledge base entry.
  - `out_of_scope`: off-topic questions were declined, not answered, transferred or hung up on.
  - `transfer_policy`: transfer to a human only when the scenario expects it.
  - `end_call_policy`: end the call only when expected, and only on the caller's final turn.
- **Judges** (`llm_agent_eval/judge.py`): anything with `evaluate(scenario, transcript, criterion) -> Verdict` is a judge.
  - `RuleJudge` reads the structured trace (tool calls and grounding ids). Deterministic, used by the tests.
  - `AnthropicJudge` sends the rubric text, the expectations, the knowledge base and the transcript to a Claude model at temperature 0 and expects a JSON verdict. A reply without a valid verdict raises an error instead of counting as a pass.

## Run it

Python 3.10 or newer, standard library only.

```bash
python -m unittest                                   # 17 tests, offline
python -m llm_agent_eval --bot v1                    # baseline round
python -m llm_agent_eval --bot v2-eager --baseline reports/<v1 run id>.json
```

The second command exits with code 1 when there are regressions, so it can gate a CI job.

To grade with an LLM instead of the rule judge:

```bash
export ANTHROPIC_API_KEY=...            # never committed; .env files are ignored
export ANTHROPIC_JUDGE_MODEL=<model id> # required, no default on purpose
python -m llm_agent_eval --bot v2-eager --judge anthropic
```

## Result of the demo round

Measured by running the commands above (rule judge, full reports in [`examples/`](examples/)):

| Bot | Scenarios passed | grounded_answers | out_of_scope | transfer_policy | end_call_policy |
|---|---|---|---|---|---|
| `v1` | 8 of 8 | 7/7 | 2/2 | 8/8 | 8/8 |
| `v2-eager` | 4 of 8 | 4/7 | 0/2 | 6/8 | 4/8 |

`v2-eager` against `v1`: 11 criterion-level regressions in 4 scenarios. One of them is easy to miss by hand: in `young-driver` every question was answered correctly, but the bot hung up one turn early, so only `end_call_policy` fails.

## What the tests prove

- The reference bot passes every scenario, and the regressed bot fails **exactly** the 11 (scenario, criterion) pairs listed in `tests/test_suite.py`, no more and no less.
- A premature hang-up is reported with the turn where it happened.
- `compare()` finds regressions and fixes in both directions, and finds none when a round is compared with itself.
- The CLI writes both reports and returns exit code 1 on regression.
- The Anthropic adapter, with a fake transport (no network, no key): it sends the configured model at temperature 0, puts the rubric text, the expectations and the knowledge base in the prompt, reads the model and key from the environment, fails loudly when either is missing, and rejects a reply that is not a valid JSON verdict.

## Limits

- **User turns are scripted.** A production setup usually has a second LLM play the persona and improvise toward the mission; here the turns are fixed so the suite is reproducible.
- **The bot is a keyword matcher**, not an LLM. It exists to produce realistic failure modes for the evaluation to catch; the evaluation code does not depend on how the bot works, only on its transcript.
- **The LLM judge was not run against the API in this repository** and is not calibrated. Before trusting it, grade a set of transcripts by hand and measure how often the judge agrees, criterion by criterion.
- The rule judge relies on the trace (tool calls and grounding ids). It cannot tell whether the wording of an answer is polite or accurate; that is what the LLM judge is for.
