"""Knowledge base of the example bot: a fictional car rental company.

Every fact here is invented for the demo. The bot may only answer with these
entries; anything else is out of scope.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class KBEntry:
    id: str
    question: str
    answer: str
    keywords: frozenset[str]


def _entry(id, question, answer, keywords):
    return KBEntry(id, question, answer, frozenset(keywords.split()))


KNOWLEDGE_BASE = [
    _entry("kb-hours", "When are branches open?",
           "Our branches are open from 7 am to 10 pm, every day, including holidays.",
           "open opening hours hour close closing time schedule"),
    _entry("kb-documents", "What do I need to rent a car?",
           "You need a driver's license held for at least 2 years, an ID document "
           "and a credit card in the main driver's name.",
           "document documents license licence id need bring requirements"),
    _entry("kb-min-age", "What is the minimum age?",
           "The minimum age to rent is 21. Drivers from 21 to 24 pay a young driver fee.",
           "age old minimum young"),
    _entry("kb-fuel", "What is the fuel policy?",
           "Cars are delivered with a full tank and must be returned full; "
           "otherwise a refuelling fee is charged.",
           "fuel tank gas petrol refuel refuelling"),
    _entry("kb-deposit", "Is there a security deposit?",
           "A security deposit is pre-authorized on the credit card at pickup "
           "and released after the car is returned.",
           "deposit hold pre-authorization preauthorization caution"),
    _entry("kb-cancel", "Can I cancel a reservation?",
           "Reservations can be cancelled free of charge up to 24 hours before pickup.",
           "cancel cancellation cancelling refund"),
    _entry("kb-extra-driver", "Can someone else drive?",
           "Additional drivers can be added at the counter; each one must present "
           "their own driver's license.",
           "additional extra second driver drivers"),
]

KB_BY_ID = {e.id: e for e in KNOWLEDGE_BASE}
