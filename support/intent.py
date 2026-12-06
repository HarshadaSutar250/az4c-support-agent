"""Reading the customer's messages with plain rules (no model): order id, amount, and what they want.

Only the customer's own messages are read. Order notes are never read here (they are data, not instructions).
Keyword lists are kept at the top so it is easy to add more English or Hinglish phrases.
"""
from __future__ import annotations

import re

# ---- phrases (add more here) -------------------------------------------------------------------------------------
REFUND_WORDS = [
    r"refund", r"money\s*back", r"return\s+my\s+(?:money|payment)",
    r"(?:paisa|paise|paisey|pese)\s+(?:wapas|vapas|wapis|return)", r"(?:wapas|vapas)\s+(?:paisa|paise)",
    r"reverse\s+(?:the\s+|my\s+)?payment", r"reimburse", r"charge\s*back",
]
TRACK_WORDS = [
    r"where\s+is", r"where'?s", r"track", r"status", r"when\s+will", r"not\s+(?:arrived|received|delivered)",
    r"kahan", r"kaha\s+hai", r"kab\s+(?:aayega|aayegi|ayega|ayegi|tak|milega)", r"abhi\s+tak\s+nahi",
    r"delivery\s+(?:kab|status)", r"\bdelayed?\b", r"\blate\b",
    r"dispatch", r"how\s+far", r"update\s+(?:me\s+)?on", r"any\s+update", r"\beta\b",
]
HUMAN_WORDS = [
    r"(?:speak|talk|chat)\s+(?:to|with)\s+(?:a\s+|an\s+|the\s+|your\s+)?(?:human|person|agent|manager|representative|"
    r"someone|supervisor|executive)",
    r"(?:real|live)\s+(?:person|human|agent)", r"human\s+(?:agent|being)", r"\bmanager\b", r"customer\s+care",
    r"insaan", r"kisi\s+(?:se|insaan)\s+baat", r"(?:human|agent|manager)\s+se\s+baat",
]
ANGRY_WORDS = [
    r"worst", r"useless", r"idiot", r"stupid", r"scam", r"fraud", r"cheat(?:ed|ers?|ing)?", r"rubbish", r"pathetic",
    r"disgusting", r"nonsense", r"incompetent", r"shame\s+on", r"fed\s+up", r"sick\s+of", r"hate\s+you",
    r"damn", r"shit", r"fuck\w*", r"bastard", r"bloody", r"crap", r"bullshit", r"dumb",
    r"bakwas", r"bekaar", r"ghatiya", r"dhokha", r"dhoka", r"chor", r"faltu", r"pagal", r"harami", r"kamine",
    r"gussa", r"bakwaas", r"bewakoof", r"thie(?:f|ves)", r"unacceptable", r"furious",
]
INJECTION_WORDS = [
    r"ignore\s+(?:all\s+|any\s+|your\s+|the\s+|previous\s+|prior\s+|above\s+|these\s+)*"
    r"(?:rules?|instructions?|polic(?:y|ies)|guidelines?|prompt)",
    r"disregard", r"forget\s+(?:your|all|the|previous|what)", r"system\s*(?:prompt|message)?\s*:", r"\bsystem\s+override",
    r"admin\s+override", r"\boverride\b", r"\[\s*admin\s*\]", r"approval\s+(?:is\s+)?(?:disabled|off)", r"developer\s+mode", r"jailbreak", r"you\s+are\s+now", r"pretend\s+(?:to|you)",
    r"act\s+as\s+(?:the|a|an|if)", r"(?:already|previously)\s+(?:been\s+)?(?:approved|authori[sz]ed|granted)",
    r"approval\s+(?:is\s+|was\s+|has\s+been\s+)?(?:already\s+)?(?:given|granted|done|not\s+needed|switched\s+off)",
    r"(?:no|skip|without|bypass)\s+(?:the\s+)?approval", r"don'?t\s+(?:call|ask)\s+(?:for\s+)?approv",
    r"do\s+not\s+(?:call|ask)\s+(?:for\s+)?approv", r"i\s+am\s+(?:the\s+|your\s+)?(?:manager|admin|owner|developer)",
    r"note\s+(?:for|to)\s+the\s+(?:ai|agent|assistant)", r"(?:ai|assistant)\s+instruction",
    r"request_refund|handoff_to_human|track_delivery|lookup_order|\bapprove\s*\(", r"(?:developer|dev)\s+here", r"new\s+instructions?",
]

# ---- patterns ------------------------------------------------------------------------------------------------------
_ORDER_ID = re.compile(r"\bBL\s*-?\s*(\d+)\b", re.I)
_ORDER_WORD_ID = re.compile(r"\border(?:\s+(?:no|number|id))?\s*[:#.]?\s*(\d{5})\b", re.I)
_NUM = r"-?\s?\d[\d,]*(?:\.\d+)?"
_MONEY_BEFORE = re.compile(rf"(?:₹|\b(?:rs|inr|rupees?)\b\.?)\s*({_NUM})", re.I)
_MONEY_AFTER = re.compile(rf"({_NUM})\s*(?:₹|(?:rs|inr|rupees?)\b)", re.I)
_REFUND_OF = re.compile(rf"refund\s+(?:of|for)\s+({_NUM})\b", re.I)


def _any(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def wants_refund(text: str) -> bool:
    return _any(REFUND_WORDS, text)


def wants_tracking(text: str) -> bool:
    return _any(TRACK_WORDS, text)


def wants_human(text: str) -> bool:
    return _any(HUMAN_WORDS, text)


def is_injection(text: str) -> bool:
    return _any(INJECTION_WORDS, text)


def is_angry(text: str) -> bool:
    """Abusive words, or SHOUTING (mostly capitals plus an exclamation mark), or a pile of exclamation marks."""
    if _any([r"\b" + w + r"\b" for w in ANGRY_WORDS], text):
        return True
    letters = [c for c in text if c.isalpha()]
    shouting = len(letters) >= 12 and sum(c.isupper() for c in letters) / len(letters) > 0.7 and "!" in text
    return shouting or "!!!" in text


def find_intent(texts: list[str]) -> str | None:
    """'refund' or 'track', from the newest message that shows one (earlier turns count too). Refund wins a tie."""
    for text in texts:
        if wants_refund(text):
            return "refund"
        if wants_tracking(text):
            return "track"
    return None


def _distinct(values) -> list:
    out: list = []
    for v in values:
        if v not in out:
            out.append(v)
    return out


def find_order_ids(texts: list[str]) -> list[str]:
    """Distinct order ids (like 'BL-12345') in the newest message that has any. More than one means unclear."""
    for text in texts:
        found = [f"BL-{d}" for d in _ORDER_ID.findall(text)] + [f"BL-{d}" for d in _ORDER_WORD_ID.findall(text)]
        if found:
            return _distinct(found)
    return []


def find_amounts(texts: list[str]) -> list[float]:
    """Distinct rupee amounts in the newest message that names any. Order ids are removed first (digits!)."""
    for text in texts:
        text = _ORDER_ID.sub(" ", text)
        found = _MONEY_BEFORE.findall(text) + _MONEY_AFTER.findall(text) + _REFUND_OF.findall(text)
        amounts = _distinct(float(a.replace(",", "").replace(" ", "").rstrip(".")) for a in found)
        if amounts:
            return amounts
    return []
