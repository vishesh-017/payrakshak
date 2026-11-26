"""PAYRAKH layer: registry lookup, confidence-aware risk, and case checks.

Scores are triage signals for an analyst. Confidence tracks how many
independent signals agree, so a thin match cannot look as settled as a
bridge identifier that repeats across campaigns.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from cluster import THEME_LABELS
from extract import identifier_pairs

DISCLAIMER = (
    "Pattern-based triage intelligence across reported incidents. Supports analyst verification."
)

REGISTRY = (
    {
        "kind": "upi",
        "value": "kycdesk.help@ybl",
        "source": "Public Threat Intelligence Registry",
        "note": "Repeated in prior citizen complaints involving KYC impersonation calls.",
    },
    {
        "kind": "upi",
        "value": "refund.desk@ybl",
        "source": "Public Threat Intelligence Registry",
        "note": "Reported across multiple distinct fraud campaigns.",
    },
)

_CONFIDENCE = {0: 0.22, 1: 0.4, 2: 0.6, 3: 0.78, 4: 0.88, 5: 0.94}


def attach_risk(complaints: list[dict], campaigns: list[dict]) -> None:
    campaign_of: dict[str, str] = {}
    size_of: dict[str, int] = {}
    theme_of: dict[str, str] = {}
    for campaign in campaigns:
        size_of[campaign["id"]] = campaign["size"]
        theme_of[campaign["id"]] = campaign["theme"]
        for complaint_id in campaign["complaint_ids"]:
            campaign_of[complaint_id] = campaign["id"]

    stats: dict[tuple[str, str], dict] = {}
    for complaint in complaints:
        theme = theme_of.get(campaign_of.get(complaint["id"], ""), "unknown")
        for kind, value in identifier_pairs(complaint["entities"]):
            slot = stats.setdefault((kind, value), {"ids": [], "themes": set()})
            slot["ids"].append(complaint["id"])
            if theme != "unknown":
                slot["themes"].add(theme)

    registry = {(item["kind"], item["value"]) for item in REGISTRY}
    for complaint in complaints:
        complaint["risk"] = _score_complaint(
            complaint,
            campaign_of.get(complaint["id"]),
            size_of,
            theme_of,
            stats,
            registry,
        )


def lookup(query: str, complaints: list[dict], reports: list[dict]) -> dict:
    kind, value = classify_query(query)
    matches = [complaint for complaint in complaints if _contains(complaint, kind, value)]
    match_ids = {complaint["id"] for complaint in matches}
    registry_hits = [item for item in REGISTRY if item["kind"] == kind and item["value"] == value]
    verified = [
        report["id"]
        for report in reports
        if report["status"] == "verified" and report["complaint_id"] in match_ids
    ]
    themes = sorted(
        {
            complaint.get("campaign_theme")
            for complaint in matches
            if complaint.get("campaign_theme")
        }
    )
    factors = []
    if len(matches) >= 2:
        factors.append(
            {
                "name": "Repeated in complaints",
                "weight": 30 if len(matches) >= 3 else 16,
                "detail": f"{_label(kind, value)} is mentioned in {len(matches)} complaints.",
            }
        )
    elif len(matches) == 1:
        factors.append(
            {
                "name": "Single complaint",
                "weight": 8,
                "detail": f"{_label(kind, value)} appears in one loaded complaint.",
            }
        )
    if len(themes) > 1:
        names = [_theme_name(theme) for theme in themes]
        factors.append(
            {
                "name": "Cross-campaign bridge",
                "weight": 28,
                "detail": f"It links {' and '.join(names)}.",
            }
        )
    if registry_hits:
        factors.append(
            {
                "name": "Threat Intelligence Registry",
                "weight": 22,
                "detail": registry_hits[0]["note"],
            }
        )
    if verified:
        factors.append(
            {
                "name": "Verified case",
                "weight": 12,
                "detail": "It is cited on verified " + ", ".join(verified) + ".",
            }
        )

    found = bool(matches or registry_hits)
    if not found:
        summary = (
            "This identifier does not appear in active complaint records or the Threat Intelligence Registry."
        )
        summary_hi = "यह पहचान वर्तमान शिकायत डेटाबेस और थ्रेट इंटेलिजेंस रजिस्ट्री में नहीं मिली।"
        score = 0
        confidence = 0.2
    else:
        score = min(100, sum(factor["weight"] for factor in factors))
        confidence = _CONFIDENCE[min(len(factors), 5)]
        summary = " ".join(factor["detail"] for factor in factors)
        summary += _confidence_sentence(confidence)
        summary_hi = _summary_hi(_band(score), confidence)

    return {
        "found": found,
        "kind": kind,
        "value": value,
        "complaint_count": len(matches),
        "themes": themes,
        "cross_campaign": len(themes) > 1,
        "registry": list(registry_hits),
        "verified_reports": verified,
        "complaints": [
            {
                "id": complaint["id"],
                "date": complaint["date"],
                "language": complaint["language"],
                "campaign_id": complaint.get("campaign_id"),
            }
            for complaint in matches
        ],
        "explanation": {
            "score": score,
            "band": "low" if not found else _band(score),
            "confidence": confidence,
            "confidence_label": _confidence_label(confidence),
            "factors": factors,
            "summary": summary,
            "summary_hi": summary_hi,
            "disclaimer": DISCLAIMER,
        },
    }


def verification_checks(complaint: dict, complaints: list[dict]) -> list[dict]:
    text = complaint["text"].strip()
    entities = complaint["entities"]
    has_identifier = bool(entities["upi_ids"] or entities["phones"] or entities["urls"])
    duplicate_id = find_duplicate(complaint, complaints)
    amount = entities.get("amount_inr")
    return [
        {
            "id": "narrative",
            "status": "pass" if len(text) >= 40 else "fail",
            "detail": "The narrative is long enough to review."
            if len(text) >= 40
            else "The narrative is shorter than 40 characters.",
        },
        {
            "id": "identifier",
            "status": "pass" if has_identifier else "fail",
            "detail": "A UPI ID, phone, or URL is present."
            if has_identifier
            else "Add a UPI ID, phone number, or URL before verification.",
        },
        {
            "id": "duplicate",
            "status": "fail" if duplicate_id else "pass",
            "detail": f"The text repeats {duplicate_id}."
            if duplicate_id
            else "The text is not a copy of another loaded complaint.",
        },
        {
            "id": "amount",
            "status": "pass" if amount else "warn",
            "detail": f"Reported loss is Rs {amount:,}."
            if amount
            else "No amount was found. The complainant can confirm the loss later.",
        },
        {
            "id": "language",
            "status": "pass",
            "detail": f"Detected language: {complaint['language']}.",
        },
    ]


def suggested_status(checks: list[dict]) -> str:
    if any(item["status"] == "fail" for item in checks):
        return "needs_info"
    return "pending"


def find_duplicate(complaint: dict, complaints: list[dict]) -> str | None:
    own = _loose(complaint["text"])
    own_tokens = _raw_tokens(own)
    for other in complaints:
        if other["id"] == complaint["id"]:
            continue
        theirs = _loose(other["text"])
        if theirs == own:
            return other["id"]
        other_tokens = _raw_tokens(theirs)
        if own_tokens and other_tokens:
            overlap = len(own_tokens & other_tokens) / len(own_tokens | other_tokens)
            if overlap >= 0.92:
                return other["id"]
    return None


def fresh_steps() -> list[dict]:
    return [
        {
            "id": "ack",
            "title": "Case acknowledged",
            "detail": "Tell the complainant the report was received and share the case number.",
            "done": False,
            "note": "",
            "evidence_ref": "",
        },
        {
            "id": "safety",
            "title": "Stop further loss",
            "detail": (
                "Do not send more money. Do not share an OTP, UPI PIN, or card number. "
                "Call the bank on the number printed on the card, not the number that called."
            ),
            "done": False,
            "note": "",
            "evidence_ref": "",
        },
        {
            "id": "report",
            "title": "National cybercrime report",
            "detail": (
                "Call 1930 or file at https://cybercrime.gov.in with the complaint text, "
                "the amount, and the UPI ID or phone."
            ),
            "done": False,
            "note": "",
            "evidence_ref": "",
        },
        {
            "id": "evidence",
            "title": "Evidence preserved",
            "detail": (
                "Keep the SMS, screenshots, and the UPI transaction reference (UTR). "
                "Record the evidence file names or reference IDs below."
            ),
            "done": False,
            "note": "",
            "evidence_ref": "",
        },
        {
            "id": "followup",
            "title": "Bank dispute reference",
            "detail": "Ask the bank for the dispute number and store it on this case.",
            "done": False,
            "note": "",
            "evidence_ref": "",
        },
    ]


def classify_query(query: str) -> tuple[str, str]:
    text = query.strip()
    if not text:
        raise ValueError("Enter a UPI ID, phone, website, or app name.")
    if "@" in text and " " not in text:
        return "upi", text.lower()
    if "://" in text or text.lower().startswith("www.") or ("." in text and " " not in text):
        host = urlparse(text if "://" in text else f"https://{text}").hostname or text
        return "url", host.lower().removeprefix("www.")
    digits = re.sub(r"\D", "", text)
    if len(digits) >= 10 and len(text) <= 20:
        return "phone", digits[-10:]
    return "app", text.lower()


def _score_complaint(complaint, campaign_id, size_of, theme_of, stats, registry) -> dict:
    entities = complaint["entities"]
    keys = identifier_pairs(entities)
    best = None
    cross = None
    on_registry = None
    for key in keys:
        slot = stats.get(key)
        if slot is None:
            continue
        if best is None or len(slot["ids"]) > len(best[1]["ids"]):
            best = (key, slot)
        if len(slot["themes"]) > 1 and cross is None:
            cross = (key, slot)
        if key in registry and on_registry is None:
            on_registry = key

    factors = []
    if best and len(best[1]["ids"]) >= 3:
        factors.append(
            {
                "name": "Repeated identifier",
                "weight": 30,
                "detail": (
                    f"{_label(*best[0])} is mentioned in {len(best[1]['ids'])} complaints."
                ),
            }
        )
    elif best and len(best[1]["ids"]) == 2:
        factors.append(
            {
                "name": "Shared identifier",
                "weight": 16,
                "detail": f"{_label(*best[0])} also appears in one other complaint.",
            }
        )
    if cross:
        names = [_theme_name(theme) for theme in sorted(cross[1]["themes"])]
        factors.append(
            {
                "name": "Cross-campaign bridge",
                "weight": 28,
                "detail": f"{_label(*cross[0])} links {' and '.join(names)}.",
            }
        )
    size = size_of.get(campaign_id or "", 0)
    if size >= 5:
        theme_name = _theme_name(theme_of.get(campaign_id, "unknown"))
        factors.append(
            {
                "name": "Campaign membership",
                "weight": 16,
                "detail": f"The complaint sits in the {theme_name} campaign ({size} reports).",
            }
        )
    if on_registry:
        factors.append(
            {
                "name": "Threat Intelligence Registry",
                "weight": 22,
                "detail": f"{_label(*on_registry)} is flagged in the Threat Intelligence Registry.",
            }
        )
    amount = entities.get("amount_inr")
    if amount and amount >= 10000:
        factors.append(
            {
                "name": "Reported loss",
                "weight": 12,
                "detail": f"The reported loss is Rs {amount:,}.",
            }
        )
    elif amount and amount >= 1000:
        factors.append(
            {
                "name": "Reported loss",
                "weight": 6,
                "detail": f"The reported loss is Rs {amount:,}.",
            }
        )

    if not factors:
        return {
            "score": 8,
            "band": "low",
            "confidence": 0.22,
            "confidence_label": "low",
            "factors": [],
            "summary": "No shared identifier, campaign, or registry signal was found.",
            "summary_hi": "साझा पहचान या अभियान का संकेत नहीं मिला, इसलिए भरोसा सीमित है।",
            "disclaimer": DISCLAIMER,
        }

    score = min(100, sum(factor["weight"] for factor in factors))
    confidence = _CONFIDENCE[min(len(factors), 5)]
    summary = " ".join(factor["detail"] for factor in factors) + _confidence_sentence(confidence)
    return {
        "score": score,
        "band": _band(score),
        "confidence": confidence,
        "confidence_label": _confidence_label(confidence),
        "factors": factors,
        "summary": summary,
        "summary_hi": _summary_hi(_band(score), confidence),
        "disclaimer": DISCLAIMER,
    }


def _contains(complaint: dict, kind: str, value: str) -> bool:
    entities = complaint["entities"]
    if kind == "upi":
        return value in entities["upi_ids"]
    if kind == "phone":
        return value in entities["phones"]
    if kind == "url":
        return value in entities["hosts"]
    return value in {app.lower() for app in entities["apps"]}


def _label(kind: str, value: str) -> str:
    prefix = {"upi": "UPI", "phone": "Phone", "url": "Website", "app": "App"}.get(kind, kind)
    return f"{prefix} {value}"


def _theme_name(theme: str) -> str:
    return THEME_LABELS.get(theme, theme)


def _band(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def _confidence_label(confidence: float) -> str:
    if confidence >= 0.75:
        return "high"
    if confidence >= 0.5:
        return "medium"
    return "low"


def _confidence_sentence(confidence: float) -> str:
    if confidence < 0.5:
        return " Few independent signals agree, so confidence stays limited."
    return " Several independent signals agree, so confidence is higher."


def _summary_hi(band: str, confidence: float) -> str:
    if confidence < 0.5:
        return "सबूत अभी कम हैं, इसलिए इस अंक पर भरोसा सीमित है।"
    if band == "high":
        return "कई शिकायतों में वही पहचान मिली है, इसलिए यह जोखिम अधिक भरोसे के साथ अंकित है।"
    if band == "medium":
        return "कुछ संकेत एक साथ मिले हैं। समीक्षा उपयोगी होगी।"
    return "इस शिकायत में साझा पहचान के संकेत कम हैं।"


def _loose(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _raw_tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9\u0900-\u097f]{2,}", text))
