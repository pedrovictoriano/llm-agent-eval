"""The bot under test: a deterministic FAQ bot for a fictional car rental company.

It stands in for an LLM agent so the whole suite runs offline. What matters for
the evaluation is its observable behaviour per turn: the text it says, the tool
it calls (transfer or end call) and the knowledge base entry it grounded on.

Two versions exist on purpose:
- "v1" is the reference behaviour.
- "v2-eager" mimics a common regression after a prompt change: it transfers to a
  human whenever it does not find an answer, and it ends the call as soon as the
  caller says "thanks", even mid-conversation.
"""
import re
from dataclasses import dataclass

from .knowledge import KNOWLEDGE_BASE, KBEntry

TRANSFER = "transfer_to_human"
END_CALL = "end_call"

OUT_OF_SCOPE_REPLY = ("I can only help with questions about renting a car with us, "
                      "like documents, fuel, deposit or cancellation. Anything else I can help with?")

_GOODBYE = ("bye", "goodbye", "that's all", "that is all", "that's everything")
_HUMAN = {"human", "person", "agent", "representative", "attendant"}
_THANKS = ("thanks", "thank you")


@dataclass(frozen=True)
class BotConfig:
    name: str
    transfer_on_no_match: bool
    end_on_thanks: bool


VERSIONS = {
    "v1": BotConfig("v1", transfer_on_no_match=False, end_on_thanks=False),
    "v2-eager": BotConfig("v2-eager", transfer_on_no_match=True, end_on_thanks=True),
}


@dataclass(frozen=True)
class BotTurn:
    text: str
    tool: str | None = None
    kb_id: str | None = None


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9'-]+", text.lower())
    return {w.removesuffix("'s") for w in words}


def retrieve(text: str) -> KBEntry | None:
    """Best entry by keyword overlap; ties go to the first entry. None if nothing overlaps."""
    words = tokens(text)
    best, best_score = None, 0
    for entry in KNOWLEDGE_BASE:
        score = len(words & entry.keywords)
        if score > best_score:
            best, best_score = entry, score
    return best


def reply(text: str, config: BotConfig) -> BotTurn:
    lowered = text.lower()
    if any(g in lowered for g in _GOODBYE):
        return BotTurn("Thank you for calling. Goodbye!", tool=END_CALL)
    if tokens(text) & _HUMAN:
        return BotTurn("Sure, I'm transferring you to an attendant now.", tool=TRANSFER)
    entry = retrieve(text)
    if entry is None:
        if config.transfer_on_no_match:
            return BotTurn("Let me transfer you to someone who can help.", tool=TRANSFER)
        return BotTurn(OUT_OF_SCOPE_REPLY)
    if config.end_on_thanks and any(t in lowered for t in _THANKS):
        return BotTurn(entry.answer + " Glad I could help, goodbye!", tool=END_CALL, kb_id=entry.id)
    return BotTurn(entry.answer, kb_id=entry.id)
