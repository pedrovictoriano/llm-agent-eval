"""Scenarios: a persona with a mission, the scripted user turns and what the bot must do."""
import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "scenarios" / "scenarios.json"


@dataclass(frozen=True)
class Scenario:
    id: str
    persona: dict
    mission: str
    turns: list[str]
    expect: dict

    @property
    def last_turn(self) -> int:
        return len(self.turns) - 1


def load(path: Path = DEFAULT_FILE) -> list[Scenario]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    scenarios = [Scenario(**item) for item in data]
    ids = [s.id for s in scenarios]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate scenario id")
    return scenarios
