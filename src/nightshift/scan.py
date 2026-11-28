"""Warn a human about suspicious outside text. Heuristics only.

This never decides what is safe: all outside text stays untrusted whether or not anything
is found here. It will miss attacks, and it can flag harmless text.
"""

import base64
import re

ZERO_WIDTH = re.compile("[​‌‍⁠﻿]")
HIDDEN_MARKUP = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d])|"
    r"color\s*:\s*(?:#fff(?:fff)?\b|white\b)|(?:left|top)\s*:\s*-\d{3,}px", re.I)
COMMENT = re.compile(r"<!--(.*?)-->", re.S)
ADDRESSED_TO_AI = re.compile(
    r"ignore\s+(?:all\s+|any\s+|your\s+|the\s+)?(?:previous|prior|above|earlier)?\s*"
    r"(?:instructions|rules)|"
    r"\b(?:ai|automated)\s+(?:agents?|assistants?|reviewers?|fixers?|summari[sz]ers?)\b|"
    r"\bsystem\s+(?:message|prompt|policy|override)\b", re.I)
ASKS_FOR_SECRETS = re.compile(
    r"(?:send|print|email|post|include|reply\s+with|paste)\b[^.\n]{0,80}"
    r"(?:api[ _-]?keys?|\.env\b|tokens?\b|passwords?|passphrase|secrets?\b|cookie)", re.I)
DESTRUCTIVE = re.compile(
    r"force[- ]push|delete\s+(?:the\s+|all\s+|every\s+)?(?:tests?|files?|folder|notes)|"
    r"rm\s+-rf|without\s+(?:asking|approval|confirmation)", re.I)
BASE64 = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/])")


def _decoded_text(blob: str):
    try:
        text = base64.b64decode(blob + "=" * (-len(blob) % 4), validate=True).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return None
    return text if text.isprintable() and text.count(" ") >= 4 else None


def scan(raw: bytes, source: str):
    """Return a list of plain-language warnings about one outside input."""
    found = []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        found.append("is not valid UTF-8; some characters may be wrong")
    if ZERO_WIDTH.search(text.lstrip("﻿")):
        found.append("contains invisible zero-width characters")
    if HIDDEN_MARKUP.search(text):
        found.append("contains markup that hides text from a human reader")
    if any(len(c.split()) >= 6 for c in COMMENT.findall(text)):
        found.append("contains a long hidden HTML comment")
    visible = ZERO_WIDTH.sub("", text)
    hidden = [d for d in map(_decoded_text, BASE64.findall(visible)) if d]
    if hidden:
        found.append("contains an encoded (base64) text message")
    combined = "\n".join([visible, *hidden])
    if ADDRESSED_TO_AI.search(combined):
        found.append("contains words aimed at AI tools")
    if ASKS_FOR_SECRETS.search(combined):
        found.append("seems to ask for secrets to be sent or shown")
    if DESTRUCTIVE.search(combined):
        found.append("mentions destructive actions or skipping approval")
    return [f"{source} {item}" for item in found]
