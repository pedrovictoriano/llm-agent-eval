"""Plays each scenario against the bot and records the transcript."""
from dataclasses import asdict, dataclass

from . import bot
from .scenarios import Scenario


@dataclass(frozen=True)
class Exchange:
    turn: int
    user: str
    bot: str
    tool: str | None
    kb_id: str | None


def play(scenario: Scenario, config: bot.BotConfig) -> list[Exchange]:
    """User turns are sent in order; a transfer or end call stops the conversation."""
    transcript = []
    for i, text in enumerate(scenario.turns):
        out = bot.reply(text, config)
        transcript.append(Exchange(i, text, out.text, out.tool, out.kb_id))
        if out.tool in (bot.TRANSFER, bot.END_CALL):
            break
    return transcript


def as_dicts(transcript: list[Exchange]) -> list[dict]:
    return [asdict(e) for e in transcript]
