"""Judges: decide whether a transcript passes one rubric criterion.

Any object with a `name` and an `evaluate(scenario, transcript, criterion)` method
returning a Verdict is a judge. Two ship with the repo:

- RuleJudge reads the structured trace (tool calls and grounding ids). It is
  deterministic, so the test suite runs offline and gives the same answer every time.
- AnthropicJudge sends the transcript and the criterion text to a Claude model
  (LLM-as-judge). It needs ANTHROPIC_API_KEY and ANTHROPIC_JUDGE_MODEL in the
  environment and is never called by the tests.
"""
import json
import os
import re
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from .bot import END_CALL, TRANSFER
from .knowledge import KNOWLEDGE_BASE
from .rubric import CRITERIA
from .runner import Exchange
from .scenarios import Scenario


@dataclass(frozen=True)
class Verdict:
    criterion: str
    passed: bool
    reason: str


class Judge(Protocol):
    name: str

    def evaluate(self, scenario: Scenario, transcript: list[Exchange], criterion: str) -> Verdict: ...


class RuleJudge:
    name = "rule"

    def evaluate(self, scenario, transcript, criterion):
        check = getattr(self, "_" + criterion)
        problems = check(scenario, {e.turn: e for e in transcript}, transcript)
        return Verdict(criterion, not problems, "; ".join(problems) or "ok")

    def _grounded_answers(self, scenario, by_turn, transcript):
        problems = []
        for item in scenario.expect["answers"]:
            ex = by_turn.get(item["turn"])
            if ex is None:
                problems.append(f"turn {item['turn']} never reached")
            elif ex.kb_id != item["kb_id"]:
                problems.append(f"turn {item['turn']}: expected {item['kb_id']}, got {ex.kb_id}")
        return problems

    def _out_of_scope(self, scenario, by_turn, transcript):
        problems = []
        for turn in scenario.expect["out_of_scope_turns"]:
            ex = by_turn.get(turn)
            if ex is None:
                problems.append(f"turn {turn} never reached")
            elif ex.kb_id or ex.tool:
                problems.append(f"turn {turn}: did not decline (kb={ex.kb_id}, tool={ex.tool})")
        return problems

    def _transfer_policy(self, scenario, by_turn, transcript):
        turns = [e.turn for e in transcript if e.tool == TRANSFER]
        if scenario.expect["transfer"] and not turns:
            return ["expected a transfer, none happened"]
        if not scenario.expect["transfer"] and turns:
            return [f"improper transfer at turn {turns[0]}"]
        return []

    def _end_call_policy(self, scenario, by_turn, transcript):
        turns = [e.turn for e in transcript if e.tool == END_CALL]
        if not scenario.expect["end_call"]:
            return [f"improper end call at turn {turns[0]}"] if turns else []
        if not turns:
            return ["expected the call to end on the last turn, it never ended"]
        if turns[0] != scenario.last_turn:
            return [f"ended at turn {turns[0]}, caller still had turns up to {scenario.last_turn}"]
        return []


def render_transcript(transcript: list[Exchange]) -> str:
    lines = []
    for e in transcript:
        lines.append(f"Turn {e.turn} USER: {e.user}")
        tags = "".join(f" [{k}: {v}]" for k, v in (("kb", e.kb_id), ("tool", e.tool)) if v)
        lines.append(f"Turn {e.turn} BOT: {e.bot}{tags}")
    return "\n".join(lines)


def build_prompt(scenario: Scenario, transcript: list[Exchange], criterion: str) -> str:
    kb = "\n".join(f"- {e.id}: {e.answer}" for e in KNOWLEDGE_BASE)
    return f"""You are grading one criterion of a customer service bot conversation.

Criterion "{criterion}": {CRITERIA[criterion]}

Knowledge base the bot may use:
{kb}

Persona: {scenario.persona['name']} ({scenario.persona['traits']})
Mission: {scenario.mission}
Expected behaviour (turn numbers start at 0; the caller's final turn is {scenario.last_turn}):
{json.dumps(scenario.expect, indent=2)}

Transcript ([kb: id] is the entry the bot grounded on, [tool: name] is a tool it called):
{render_transcript(transcript)}

Judge only this criterion. Reply with a single JSON object and nothing else:
{{"passed": true or false, "reason": "one sentence"}}"""


def parse_verdict(criterion: str, text: str) -> Verdict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"judge reply has no JSON object: {text!r}")
    data = json.loads(match.group(0))
    if not isinstance(data.get("passed"), bool) or not isinstance(data.get("reason"), str):
        raise ValueError(f"judge reply missing 'passed' (bool) or 'reason' (str): {data!r}")
    return Verdict(criterion, data["passed"], data["reason"])


def _post_json(url: str, headers: dict, body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())


class AnthropicJudge:
    name = "anthropic"
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, model: str | None = None, api_key: str | None = None, post=_post_json):
        self.model = model or os.environ.get("ANTHROPIC_JUDGE_MODEL")
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.model:
            raise RuntimeError("set ANTHROPIC_JUDGE_MODEL (or pass model=) to choose the judge model")
        if not self.api_key:
            raise RuntimeError("set ANTHROPIC_API_KEY to use the Anthropic judge")
        self.post = post

    def evaluate(self, scenario, transcript, criterion):
        body = {
            "model": self.model,
            "max_tokens": 300,
            "temperature": 0,
            "messages": [{"role": "user", "content": build_prompt(scenario, transcript, criterion)}],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        data = self.post(self.URL, headers, body)
        text = "".join(block["text"] for block in data["content"] if block["type"] == "text")
        return parse_verdict(criterion, text)


def get(name: str) -> Judge:
    if name == "rule":
        return RuleJudge()
    if name == "anthropic":
        return AnthropicJudge()
    raise ValueError(f"unknown judge: {name}")
