"""Behaviour tests for clustering, the fraud graph, and the API."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

os.environ["PAYRAKH_STATE"] = str(Path(tempfile.mkdtemp(prefix="payrakh-")) / "state.json")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cluster import THEME_WORDS, content_tokens, theme_scores
from extract import extract_entities
from pipeline import analyze
from seed import build_seed
import server


def test_extraction_reads_hindi_and_english():
    english = extract_entities(
        "SBI KYC Verify took Rs 25,000 via kycdesk.help@ybl from +91-9811100001. "
        "https://sbi-kyc-help.example/update"
    )
    assert "kycdesk.help@ybl" in english["upi_ids"]
    assert "9811100001" in english["phones"]
    assert "sbi-kyc-help.example" in english["hosts"]
    assert "SBI KYC Verify" in english["apps"]
    assert english["amount_inr"] == 25000

    hindi = extract_entities(
        "केवाईसी एक्सपायर हो गई। 22000 रुपये UPI kycdesk.help@ybl पर गए। नंबर 9811100002।"
    )
    assert hindi["upi_ids"] == ["kycdesk.help@ybl"]
    assert hindi["phones"] == ["9811100002"]
    assert hindi["amount_inr"] == 22000


def test_each_story_uses_only_its_own_stems():
    for row in build_seed():
        scores = theme_scores(row["text"])
        if row["theme_hint"] == "noise":
            assert all(value == 0 for value in scores.values()), row["text"]
            continue
        tokens = set(content_tokens(row["text"]))
        missing = THEME_WORDS[row["theme_hint"]] - tokens
        assert not missing, (row["id"], missing, row["text"])
        others = {theme: score for theme, score in scores.items() if theme != row["theme_hint"]}
        assert all(score == 0 for score in others.values()), (row["text"], scores)


def test_campaigns_follow_language_and_lifecycle():
    result = analyze(build_seed())
    complaints = result["complaints"]
    assert len(complaints) == 36
    languages = Counter(row["language"] for row in complaints if row["theme_hint"] != "noise")
    assert languages["en"] >= 4
    assert languages["hi"] >= 4
    assert languages["mixed"] >= 2

    by_theme: dict[str, set[int]] = {}
    for row in complaints:
        if row["theme_hint"] == "noise":
            assert row["cluster_id"] == -1, row["id"]
            continue
        by_theme.setdefault(row["theme_hint"], set()).add(row["cluster_id"])
        assert row["cluster_id"] != -1
    assert {theme: next(iter(labels)) for theme, labels in by_theme.items()}
    assert all(len(labels) == 1 for labels in by_theme.values()), by_theme
    assert len({next(iter(labels)) for labels in by_theme.values()}) == 4

    stages = {campaign["theme"]: campaign["lifecycle"]["stage"] for campaign in result["campaigns"]}
    assert stages == {
        "kyc": "ACTIVE",
        "loan": "EMERGING",
        "investment": "RESURGENT",
        "delivery": "DECLINED",
    }


def test_shared_identifiers_form_two_networks():
    result = analyze(build_seed())
    networks = result["graph"]["networks"]

    def themes_of(network: dict) -> set[str]:
        ids = set(network["complaint_ids"])
        return {
            row["theme_hint"]
            for row in result["complaints"]
            if row["id"] in ids and row["theme_hint"] != "noise"
        }

    theme_sets = [themes_of(network) for network in networks]
    assert any({"kyc", "loan"} <= themes for themes in theme_sets), theme_sets
    assert any({"investment", "delivery"} <= themes for themes in theme_sets), theme_sets
    assert not any("kyc" in themes and "investment" in themes for themes in theme_sets)

    hub_values = [hub["value"] for hub in result["graph"]["hubs"][:5]]
    assert "9800000099" in hub_values
    assert "refund.desk@ybl" in hub_values
    bridge = next(hub for hub in result["graph"]["hubs"] if hub["value"] == "9800000099")
    assert bridge["cross_campaign"] is True


def test_confidence_is_lower_when_evidence_is_thin():
    result = analyze(build_seed())
    noise = [row for row in result["complaints"] if row["theme_hint"] == "noise"]
    linked = [
        row
        for row in result["complaints"]
        if "9800000099" in row["text"] or "refund.desk@ybl" in row["text"]
    ]
    assert linked and noise
    assert max(row["risk"]["confidence"] for row in linked) > max(row["risk"]["confidence"] for row in noise)
    assert max(row["risk"]["score"] for row in linked) >= 70
    assert all(row["risk"]["confidence"] < 0.5 for row in noise)
    assert all(row["risk"]["disclaimer"] for row in result["complaints"])


def test_seed_complaints_are_not_duplicates():
    from risk import find_duplicate

    complaints = analyze(build_seed())["complaints"]
    for complaint in complaints:
        assert find_duplicate(complaint, complaints) is None, complaint["id"]


def test_api_ingestion_lookup_and_victim_flow():
    server.reload_state()
    status, health = server.dispatch("GET", "/api/health", None)
    assert status == 200 and health["status"] == "ok"

    status, overview = server.dispatch("GET", "/api/overview", None)
    assert status == 200
    assert overview["counts"]["campaigns"] == 4
    assert overview["counts"]["networks"] == 2
    assert "NPCI" in overview["notice"]["lookup"]

    hindi = (
        "सुबह फिर कॉल आया कि केवाईसी एक्सपायर हो गई है और ओटीपी मांगा गया। "
        "7000 रुपये UPI kycdesk.help@ybl पर निकल गए।"
    )
    status, created = server.dispatch(
        "POST",
        "/api/complaints",
        json.dumps({"text": hindi, "date": "2026-11-30"}),
    )
    assert status == 201, created
    assert created["language"] == "hi"
    assert "theme_hint" not in created
    status, campaign = server.dispatch("GET", f"/api/campaigns/{created['campaign_id']}", None)
    assert campaign["theme"] == "kyc"

    status, found = server.dispatch(
        "POST",
        "/api/lookup",
        json.dumps({"identifier": "+91 98000 00099"}),
    )
    assert status == 200
    assert found["found"] is True
    assert found["kind"] == "phone"
    assert found["value"] == "9800000099"
    assert found["cross_campaign"] is True
    assert found["complaint_count"] >= 4

    status, missing = server.dispatch(
        "POST",
        "/api/lookup",
        json.dumps({"identifier": "nobody.here@ybl"}),
    )
    assert missing["found"] is False
    assert missing["explanation"]["confidence"] <= 0.2

    status, reports = server.dispatch("GET", "/api/reports", None)
    pending = next(report for report in reports["reports"] if report["status"] == "pending")
    status, blocked = server.dispatch(
        "POST",
        f"/api/reports/{pending['id']}/victim",
        json.dumps({"step_id": "safety", "done": True}),
    )
    assert status == 409, blocked

    status, decided = server.dispatch(
        "POST",
        f"/api/reports/{pending['id']}/decision",
        json.dumps({"status": "verified", "note": "Identifiers repeat across the two campaigns."}),
    )
    assert status == 200 and decided["status"] == "verified"
    status, stepped = server.dispatch(
        "POST",
        f"/api/reports/{pending['id']}/victim",
        json.dumps({"step_id": "safety", "done": True, "note": "Use the number printed on the card."}),
    )
    assert status == 200
    safety = next(step for step in stepped["steps"] if step["id"] == "safety")
    assert safety["done"] is True
    assert safety["evidence_ref"]

    status, listing = server.dispatch("GET", "/api/complaints", None)
    duplicate_text = listing["complaints"][0]["text"]
    status, copy = server.dispatch(
        "POST",
        "/api/complaints",
        json.dumps({"text": duplicate_text, "date": "2026-11-30"}),
    )
    assert status == 201
    status, report = server.dispatch(
        "POST",
        "/api/reports",
        json.dumps({"complaint_id": copy["id"]}),
    )
    assert any(check["id"] == "duplicate" and check["status"] == "fail" for check in report["checks"])

    event = {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/api/health"}
    lambda_result = server.lambda_handler(event, None)
    assert lambda_result["statusCode"] == 200


def test_dynamodb_items_drop_empty_strings():
    from store import to_dynamo

    item = to_dynamo(
        {
            "id": "RPT-0001",
            "analyst_note": "",
            "steps": [
                {"id": "ack", "done": False, "note": "", "evidence_ref": "", "title": "Case acknowledged"}
            ],
        }
    )
    assert item["id"] == "RPT-0001"
    assert "analyst_note" not in item
    assert item["steps"][0]["done"] is False
    assert item["steps"][0]["title"] == "Case acknowledged"
    assert "note" not in item["steps"][0]
    assert "evidence_ref" not in item["steps"][0]


def test_auth_and_role_isolation():
    server.reload_state()

    # Invalid login fails
    status, bad = server.dispatch(
        "POST",
        "/api/auth/login",
        json.dumps({"username": "admin", "password": "wrong"}),
        {},
    )
    assert status == 401, bad

    # Admin login succeeds
    status, admin_auth = server.dispatch(
        "POST",
        "/api/auth/login",
        json.dumps({"username": "admin", "password": "admin@2026"}),
        {},
    )
    assert status == 200 and admin_auth["user"]["role"] == "admin"
    admin_hdr = {"authorization": f"Bearer {admin_auth['token']}"}

    # Citizen registration succeeds as role=user
    status, reg = server.dispatch(
        "POST",
        "/api/auth/register",
        json.dumps({"name": "Meera Kulkarni", "username": "meera.k", "password": "secret123"}),
        {},
    )
    assert status == 201 and reg["user"]["role"] == "user"
    user_hdr = {"authorization": f"Bearer {reg['token']}"}

    # Citizen cannot access admin-only graph or make verification decisions
    status, denied_graph = server.dispatch("GET", "/api/graph", None, user_hdr)
    assert status == 403, denied_graph
    status, denied_reset = server.dispatch("POST", "/api/reset", "{}", user_hdr)
    assert status == 403, denied_reset

    # Citizen sees only their own complaints (0 initially for newly registered Meera)
    status, user_list = server.dispatch("GET", "/api/complaints", None, user_hdr)
    assert status == 200 and len(user_list["complaints"]) == 0

    # Citizen submits a complaint with auto_report=True
    status, created = server.dispatch(
        "POST",
        "/api/complaints",
        json.dumps({
            "text": "Caller 9811100001 asked for OTP via SBI KYC Verify and took Rs 12,000 to kycdesk.help@ybl",
            "date": "2026-11-30",
            "auto_report": True,
        }),
        user_hdr,
    )
    assert status == 201 and created["submitted_by"] == "meera.k"
    assert created["report_status"] == "pending"

    # Citizen cannot verify their own report
    status, denied_decide = server.dispatch(
        "POST",
        f"/api/reports/{created['report_id']}/decision",
        json.dumps({"status": "verified", "note": "Self approve"}),
        user_hdr,
    )
    assert status == 403, denied_decide

    # Admin sees all complaints and verifies Meera's report
    status, admin_list = server.dispatch("GET", "/api/complaints", None, admin_hdr)
    assert status == 200 and len(admin_list["complaints"]) >= 37
    status, verified = server.dispatch(
        "POST",
        f"/api/reports/{created['report_id']}/decision",
        json.dumps({"status": "verified", "note": "Verified by analyst"}),
        admin_hdr,
    )
    assert status == 200 and verified["status"] == "verified"

    # Citizen can now update victim step on their own verified report
    status, stepped = server.dispatch(
        "POST",
        f"/api/reports/{created['report_id']}/victim",
        json.dumps({"step_id": "ack", "done": True, "note": "UTR 99887766 saved"}),
        user_hdr,
    )
    assert status == 200 and stepped["steps"][0]["done"] is True


def main() -> None:
    tests = [
        test_extraction_reads_hindi_and_english,
        test_each_story_uses_only_its_own_stems,
        test_campaigns_follow_language_and_lifecycle,
        test_shared_identifiers_form_two_networks,
        test_confidence_is_lower_when_evidence_is_thin,
        test_seed_complaints_are_not_duplicates,
        test_api_ingestion_lookup_and_victim_flow,
        test_dynamodb_items_drop_empty_strings,
        test_auth_and_role_isolation,
    ]
    for test in tests:
        test()
        print("passed", test.__name__)
    print("all tests passed")


if __name__ == "__main__":
    main()
