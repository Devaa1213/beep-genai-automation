"""Shared helpers: paths, constants, message normalisation."""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT, PROMPTS = ROOT / "data", ROOT / "output", ROOT / "prompts"

INTENTS = ["payment_failed", "refund_request", "certificate_not_received", "login_issue",
           "course_access", "price_question", "job_guarantee_question", "stop_messages"]

_PREFIX = re.compile(r"^(urgent|please help|pls reply|hello sir|hi|bhai|sir)\b[\s,.!?]*", re.I)
_SUFFIX = re.compile(r"[\s,.!?]*\b(pls|please|asap|thanks)\s*$|[\s!?.]+$", re.I)


def normalise(msg: str) -> str:
    """Strip politeness/urgency filler so identical requests share one key.
    Only used to look up labels; the original message text is never altered."""
    s = msg.strip().lower()
    prev = None
    while prev != s:
        prev = s
        s = _PREFIX.sub("", s)
        # keep 'please' when it is part of the request ("please stop sending messages")
        s = re.sub(r"[\s,.!?]*\b(pls|asap|thanks)\s*$", "", s)
        s = re.sub(r"[\s!?.]+$", "", s)
    return s.strip()


def read_messages():
    with open(DATA / "support_messages_200.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
