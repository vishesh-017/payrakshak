"""Identifier extraction for Indian fraud complaints.

UPI IDs, mobile numbers, URLs, app names, and amounts are pulled with
patterns. Organisation names are left to the surrounding words. A spaCy
model is intentionally not required so the same code can run in Lambda.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

UPI_RE = re.compile(
    r"\b([a-z0-9][a-z0-9.\-_]{1,40}"
    r"@(?:ybl|paytm|okaxis|okhdfcbank|oksbi|okicici|ibl|axl|apl|upi))\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?:\+91[\s\-]?|0)?([6-9]\d{9})\b")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
APP_RE = re.compile(
    r"\b((?:SBI|HDFC|ICICI|Easy|Stock|Amazon|Flipkart)\s+"
    r"(?:KYC|Loan|Profit|Delivery)\s+"
    r"(?:Verify|Update|Approval|Pro|Failed))\b",
    re.IGNORECASE,
)
AMOUNT_RES = (
    re.compile(r"(?:₹|rs\.?|inr)\s*(\d[\d,]*)(?:\.\d+)?", re.IGNORECASE),
    re.compile(r"(\d[\d,]*)(?:\.\d+)?\s*(?:रुपये|रुपए)"),
)

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_LATIN = re.compile(r"[A-Za-z]")


def extract_entities(text: str) -> dict:
    """Return normalised identifiers and the raw spans that produced them."""
    upi_ids: list[str] = []
    phones: list[str] = []
    urls: list[str] = []
    hosts: list[str] = []
    apps: list[str] = []
    spans: list[str] = []
    amount_values: list[int] = []

    for match in UPI_RE.finditer(text):
        upi_ids.append(match.group(1).lower())
        spans.append(match.group(0))

    for match in PHONE_RE.finditer(text):
        phones.append(match.group(1))
        spans.append(match.group(0))

    for match in URL_RE.finditer(text):
        raw = match.group(0).rstrip(".,);>]}")
        urls.append(raw)
        spans.append(match.group(0))
        host = urlparse(raw if "://" in raw else f"https://{raw}").hostname
        if host:
            hosts.append(host.lower().removeprefix("www."))

    for match in APP_RE.finditer(text):
        apps.append(_title_app(match.group(1)))

    for pattern in AMOUNT_RES:
        for match in pattern.finditer(text):
            amount_values.append(int(match.group(1).replace(",", "")))
            spans.append(match.group(0))

    amount_inr = max(amount_values) if amount_values else None
    return {
        "upi_ids": _uniq(upi_ids),
        "phones": _uniq(phones),
        "urls": _uniq(urls),
        "hosts": _uniq(hosts),
        "apps": _uniq(apps),
        "amount_inr": amount_inr,
        "spans": _uniq(spans),
    }


def mask_identifiers(text: str) -> str:
    """Remove identifier and amount spans so they cannot drive topic clustering."""
    spans = extract_entities(text)["spans"]
    masked = text
    for span in sorted(spans, key=len, reverse=True):
        if len(span) < 4:
            continue
        masked = masked.replace(span, " ")
    return masked


def detect_language(text: str) -> str:
    devanagari = len(_DEVANAGARI.findall(text))
    latin = len(_LATIN.findall(text))
    if devanagari >= 12 and latin >= 24:
        return "mixed"
    if devanagari >= 12:
        return "hi"
    return "en"


def identifier_pairs(entities: dict) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for value in entities.get("upi_ids", []):
        pairs.append(("upi", value))
    for value in entities.get("phones", []):
        pairs.append(("phone", value))
    for value in entities.get("hosts", []):
        pairs.append(("url", value))
    for value in entities.get("apps", []):
        pairs.append(("app", value.lower()))
    return pairs


def _title_app(value: str) -> str:
    parts = []
    for word in value.split():
        if word.isupper() and len(word) <= 5:
            parts.append(word.upper())
        else:
            parts.append(word.capitalize())
    return " ".join(parts)


def _uniq(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            out.append(value)
    return out
