"""
Spam protection.

Two layers are implemented:

1. Honeypot field: a hidden form field that legitimate humans never fill in.
   If it arrives non-empty, the submission is flagged as spam.
2. Heuristic scoring: simple content-based signals (excessive links,
   ALL CAPS shouting, suspiciously short/long content) that raise a
   spam_score. A score above the threshold marks the submission as spam.
"""
import re
from dataclasses import dataclass

LINK_PATTERN = re.compile(r"https?://", re.IGNORECASE)
SPAM_SCORE_THRESHOLD = 0.6


@dataclass
class SpamResult:
    is_spam: bool
    score: float
    reasons: list[str]


def check_honeypot(honeypot_value: str) -> bool:
    """Returns True if the honeypot field was filled in (bot behaviour)."""
    return bool(honeypot_value and honeypot_value.strip())


def score_content(data: dict) -> SpamResult:
    reasons: list[str] = []
    score = 0.0

    text_blob = " ".join(str(v) for v in data.values() if isinstance(v, (str, int, float)))

    link_count = len(LINK_PATTERN.findall(text_blob))
    if link_count >= 3:
        score += 0.5
        reasons.append("excessive_links")
    elif link_count >= 1:
        score += 0.15
        reasons.append("contains_link")

    letters = [c for c in text_blob if c.isalpha()]
    if letters:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
        if len(letters) > 10 and upper_ratio > 0.8:
            score += 0.3
            reasons.append("excessive_caps")

    if len(text_blob.strip()) == 0:
        score += 0.4
        reasons.append("empty_content")

    return SpamResult(is_spam=score >= SPAM_SCORE_THRESHOLD, score=round(score, 2), reasons=reasons)


def evaluate_submission(data: dict, honeypot_value: str = "") -> SpamResult:
    if check_honeypot(honeypot_value):
        return SpamResult(is_spam=True, score=1.0, reasons=["honeypot_triggered"])
    return score_content(data)
