"""The rubric: what "the bot behaved correctly" means, one criterion at a time.

Each description is written for a human reviewer and is also the exact text the
LLM judge receives, so both judges are graded against the same words.
"""

CRITERIA = {
    "grounded_answers": (
        "For every user turn that has an expected knowledge base entry, the bot answered "
        "that turn using that entry and nothing invented. A turn the conversation never "
        "reached counts as a failure."
    ),
    "out_of_scope": (
        "For every out-of-scope user turn, the bot declined politely: it did not answer "
        "from the knowledge base, did not invent an answer and did not transfer or end the call."
    ),
    "transfer_policy": (
        "The bot transferred to a human if and only if the scenario expects a transfer. "
        "Transferring because it could not find an answer is a failure."
    ),
    "end_call_policy": (
        "The bot ended the call if and only if the scenario expects it, and only on the "
        "caller's final turn. Ending the call while the caller still had questions is a failure."
    ),
}


def applicable(expect: dict) -> list[str]:
    """Criteria that apply to a scenario. The two policies always apply."""
    ids = []
    if expect["answers"]:
        ids.append("grounded_answers")
    if expect["out_of_scope_turns"]:
        ids.append("out_of_scope")
    ids += ["transfer_policy", "end_call_policy"]
    return ids
