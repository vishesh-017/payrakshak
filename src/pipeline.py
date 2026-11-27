"""Run extraction, clustering, lifecycle, the fraud graph, and risk."""

from __future__ import annotations

from collections import Counter, defaultdict

from cluster import THEME_LABELS, cluster_texts, label_theme
from extract import detect_language, extract_entities
from graph import THEME_COLOR, build_graph
from lifecycle import classify_lifecycle
from risk import attach_risk, fresh_steps

AS_OF = "2026-11-30"


def analyze(complaints: list[dict], as_of: str = AS_OF) -> dict:
    prepared = []
    for item in complaints:
        entities = extract_entities(item["text"])
        entities.pop("spans", None)
        row = {
            "id": item["id"],
            "text": item["text"],
            "date": item.get("date") or as_of,
            "origin": item.get("origin", "submitted"),
            "language": detect_language(item["text"]),
            "entities": entities,
            "cluster_id": -1,
            "campaign_id": None,
        }
        if item.get("theme_hint"):
            row["theme_hint"] = item["theme_hint"]
        if item.get("submitted_by"):
            row["submitted_by"] = item["submitted_by"]
        prepared.append(row)

    labels = cluster_texts([row["text"] for row in prepared])
    grouped: dict[int, list[dict]] = defaultdict(list)
    for row, label in zip(prepared, labels):
        row["cluster_id"] = label
        if label != -1:
            grouped[label].append(row)

    campaigns = []
    ordered = sorted(grouped, key=lambda label: (-len(grouped[label]), label))
    for index, label in enumerate(ordered, start=1):
        members = grouped[label]
        theme = label_theme([row["text"] for row in members])
        campaign_id = f"camp-{index}"
        dates = sorted(row["date"] for row in members)
        languages = dict(Counter(row["language"] for row in members))
        for row in members:
            row["campaign_id"] = campaign_id
            row["campaign_theme"] = theme
        campaigns.append(
            {
                "id": campaign_id,
                "cluster_id": label,
                "theme": theme,
                "label": THEME_LABELS.get(theme, theme),
                "color": THEME_COLOR.get(theme, "#78716c"),
                "complaint_ids": [row["id"] for row in members],
                "size": len(members),
                "languages": languages,
                "date_range": [dates[0], dates[-1]],
                "amount_inr": sum(row["entities"]["amount_inr"] or 0 for row in members),
                "top_upi": _top(members, "upi_ids"),
                "top_phones": _top(members, "phones"),
                "top_hosts": _top(members, "hosts"),
                "top_apps": _top(members, "apps"),
                "lifecycle": classify_lifecycle(dates, as_of),
            }
        )

    attach_risk(prepared, campaigns)
    for campaign in campaigns:
        scores = [
            row["risk"]["score"]
            for row in prepared
            if row["campaign_id"] == campaign["id"]
        ]
        campaign["top_score"] = max(scores) if scores else 0
    for row in prepared:
        row.setdefault("campaign_theme", None)

    graph = build_graph(prepared, campaigns)
    return {
        "as_of": as_of,
        "complaints": prepared,
        "campaigns": campaigns,
        "graph": graph,
    }


def initial_reports(view: dict) -> list[dict]:
    ranked = sorted(
        view["complaints"],
        key=lambda row: (row["risk"]["score"], row["risk"]["confidence"]),
        reverse=True,
    )[:3]
    specs = (
        (
            "verified",
            "Cross-campaign identifiers repeat and match the Threat Intelligence Registry.",
            {"ack", "safety"},
        ),
        ("pending", "", set()),
        ("needs_info", "Ask the complainant to confirm the payment screenshot and UTR reference.", set()),
    )
    reports = []
    for index, (complaint, spec) in enumerate(zip(ranked, specs), start=1):
        status, note, done_steps = spec
        steps = fresh_steps()
        for step in steps:
            if step["id"] in done_steps:
                step["done"] = True
                step["note"] = "Initial triage acknowledgment recorded."
        reports.append(
            {
                "id": f"RPT-{index:04d}",
                "complaint_id": complaint["id"],
                "status": status,
                "analyst_note": note,
                "steps": steps,
                "created_on": view["as_of"],
            }
        )
    return reports


def _top(members: list[dict], field: str, limit: int = 4) -> list[dict]:
    counts: Counter = Counter()
    for row in members:
        for value in row["entities"].get(field, []):
            counts[value] += 1
    return [{"value": value, "count": count} for value, count in counts.most_common(limit)]
