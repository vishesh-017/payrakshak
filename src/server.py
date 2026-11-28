"""PAYRAKHSHAK API.

Local:  python server.py
Lambda: server.lambda_handler behind API Gateway.
The dashboard is served from ../frontend locally and from Amplify on AWS.
"""

from __future__ import annotations

import json
import os
import threading
import traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from auth import authenticate, extract_bearer, issue_token, register_user, verify_token
from pipeline import AS_OF, analyze, initial_reports
from risk import fresh_steps, lookup, suggested_status, verification_checks
from seed import build_seed
from store import get_store, put_text_object

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
LOCK = threading.Lock()
CACHE: dict | None = None
STORE = None

STATUSES = {"pending", "verified", "rejected", "needs_info"}


class HttpError(Exception):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        self.message = message


def ensure() -> dict:
    global CACHE, STORE
    if CACHE is not None:
        return CACHE
    if STORE is None:
        STORE = get_store()
    raw = STORE.load()
    if raw is None:
        raw = {"complaints": build_seed(), "reports": [], "users": []}
        view = analyze(raw["complaints"])
        raw["reports"] = initial_reports(view)
        STORE.save(raw)
        _snapshot(view)
    else:
        raw.setdefault("users", [])
        view = analyze(raw["complaints"])
    CACHE = {"raw": raw, "view": view}
    return CACHE


def reload_state() -> dict:
    global CACHE
    CACHE = None
    return ensure()


def dispatch(method: str, path: str, body, headers: dict | None = None) -> tuple[int, dict]:
    with LOCK:
        try:
            return _dispatch(method.upper(), path, body, headers)
        except HttpError as exc:
            return exc.status, {"error": exc.message}


def _resolve_actor(headers: dict | None) -> tuple[dict | None, bool]:
    """Return (user_dict_or_none, enforce_auth_flag)."""
    if headers is None:
        # Internal direct calls (such as unit tests without HTTP headers)
        return {"username": "system", "name": "System", "title": "System", "role": "admin"}, False
    token = extract_bearer(headers)
    if not token:
        return None, True
    user = verify_token(token)
    if user is None:
        raise HttpError(401, "Session expired or invalid. Please sign in again.")
    return user, True


def _require_user(user: dict | None) -> dict:
    if user is None:
        raise HttpError(401, "Authentication required. Please sign in.")
    return user


def _require_admin(user: dict | None) -> dict:
    actor = _require_user(user)
    if actor.get("role") != "admin":
        raise HttpError(403, "Analyst (admin) privileges are required for this action.")
    return actor


def _dispatch(method: str, path: str, body, headers: dict | None = None) -> tuple[int, dict]:
    ensure()
    parsed = urlparse(path)
    route = parsed.path.rstrip("/") or "/"
    if route.startswith("/prod/"):
        route = route[5:] or "/"
    if method == "OPTIONS":
        return 204, {}

    data = _read_json(body) if method == "POST" else {}

    if method == "GET" and route == "/api/health":
        return 200, {"status": "ok", "service": "payrakhshak", "as_of": AS_OF}
    if method == "POST" and route == "/api/auth/login":
        return 200, _login(data)
    if method == "POST" and route == "/api/auth/register":
        return 201, _register(data)
    if method == "POST" and route == "/api/auth/logout":
        return 200, {"status": "ok"}

    user, enforce = _resolve_actor(headers)

    if method == "GET" and route == "/api/auth/me":
        actor = _require_user(user)
        return 200, {"user": actor}

    if method == "GET" and route == "/api/overview":
        return 200, _overview(user)

    if method == "GET" and route == "/api/campaigns":
        return 200, {"campaigns": _view()["campaigns"]}
    if method == "GET" and route.startswith("/api/campaigns/"):
        campaign_id = route.rsplit("/", 1)[-1]
        campaign = next((item for item in _view()["campaigns"] if item["id"] == campaign_id), None)
        if campaign is None:
            raise HttpError(404, "Campaign not found.")
        return 200, campaign

    if method == "POST" and route == "/api/lookup":
        return 200, _lookup(data, user)

    if method == "GET" and route == "/api/complaints":
        actor = _require_user(user) if enforce else user
        rows = _view()["complaints"]
        if actor and actor["role"] != "admin":
            rows = [row for row in rows if row.get("submitted_by") == actor["username"]]
        return 200, {"complaints": [_public_complaint(row) for row in rows]}

    if method == "GET" and route.startswith("/api/complaints/"):
        actor = _require_user(user) if enforce else user
        row = _complaint(route.rsplit("/", 1)[-1])
        if actor and actor["role"] != "admin" and row.get("submitted_by") != actor["username"]:
            raise HttpError(403, "You can only inspect complaints filed under your account.")
        return 200, _public_complaint(row)

    if method == "POST" and route == "/api/complaints":
        actor = _require_user(user) if enforce else user
        return 201, _add_complaint(data, actor)

    if method == "GET" and route == "/api/graph":
        _require_admin(user)
        graph = _view()["graph"]
        return 200, {"nodes": graph["nodes"], "edges": graph["edges"]}

    if method == "GET" and route == "/api/networks":
        _require_admin(user)
        return 200, {"networks": _view()["graph"]["networks"], "hubs": _view()["graph"]["hubs"]}

    if method == "GET" and route.startswith("/api/explain/"):
        _require_admin(user)
        complaint = _complaint(route.rsplit("/", 1)[-1])
        return 200, {"complaint_id": complaint["id"], "risk": complaint["risk"]}

    if method == "GET" and route == "/api/reports":
        actor = _require_user(user) if enforce else user
        reports = _raw()["reports"]
        if actor and actor["role"] != "admin":
            owned_ids = {
                row["id"]
                for row in _view()["complaints"]
                if row.get("submitted_by") == actor["username"]
            }
            reports = [report for report in reports if report["complaint_id"] in owned_ids]
        return 200, {"reports": [_public_report(report) for report in reports]}

    if method == "POST" and route == "/api/reports":
        actor = _require_user(user) if enforce else user
        return _open_report(data, actor)

    if method == "POST" and route.startswith("/api/reports/") and route.endswith("/decision"):
        _require_admin(user)
        report_id = route.split("/")[3]
        return 200, _decide(report_id, data)

    if method == "POST" and route.startswith("/api/reports/") and route.endswith("/victim"):
        actor = _require_user(user) if enforce else user
        report_id = route.split("/")[3]
        return 200, _victim(report_id, data, actor)

    if method == "POST" and route == "/api/reset":
        _require_admin(user)
        return 200, _reset()

    raise HttpError(404, "Not found.")


def _login(data: dict) -> dict:
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = authenticate(username, password, _raw().get("users"))
    if user is None:
        raise HttpError(401, "Invalid username or password.")
    return {"token": issue_token(user), "user": user}


def _register(data: dict) -> dict:
    raw = _raw()
    users = raw.setdefault("users", [])
    try:
        user = register_user(
            data.get("username") or "",
            data.get("password") or "",
            data.get("name") or "",
            users,
        )
    except ValueError as exc:
        raise HttpError(400, str(exc)) from exc
    _persist()
    return {"token": issue_token(user), "user": user}


def _add_complaint(data: dict, actor: dict | None = None) -> dict:
    text = (data.get("text") or "").strip()
    if not 10 <= len(text) <= 4000:
        raise HttpError(400, "Complaint text must be between 10 and 4000 characters.")
    date = _check_date(data.get("date") or AS_OF)
    raw = _raw()
    number = 1 + max((_seq(item["id"]) for item in raw["complaints"]), default=0)
    complaint_id = f"CMP-{number:04d}"
    record: dict = {
        "id": complaint_id,
        "text": text,
        "date": date,
        "origin": "portal" if actor and actor["username"] != "system" else "submitted",
    }
    if actor and actor["username"] != "system":
        record["submitted_by"] = actor["username"]
    raw["complaints"].append(record)
    if data.get("auto_report"):
        rep_num = 1 + max((_seq(item["id"]) for item in raw["reports"]), default=0)
        raw["reports"].append(
            {
                "id": f"RPT-{rep_num:04d}",
                "complaint_id": complaint_id,
                "status": "pending",
                "analyst_note": "",
                "steps": fresh_steps(),
                "created_on": AS_OF,
            }
        )
    _recompute()
    return _public_complaint(_complaint(complaint_id))


def _open_report(data: dict, actor: dict | None = None) -> tuple[int, dict]:
    complaint_id = data.get("complaint_id")
    complaint = _complaint(complaint_id or "")
    if actor and actor["role"] != "admin" and complaint.get("submitted_by") != actor["username"]:
        raise HttpError(403, "You can only open verification for your own complaints.")
    raw = _raw()
    existing = next((item for item in raw["reports"] if item["complaint_id"] == complaint_id), None)
    if existing:
        return 200, _public_report(existing)
    number = 1 + max((_seq(item["id"]) for item in raw["reports"]), default=0)
    report = {
        "id": f"RPT-{number:04d}",
        "complaint_id": complaint_id,
        "status": "pending",
        "analyst_note": "",
        "steps": fresh_steps(),
        "created_on": AS_OF,
    }
    raw["reports"].append(report)
    _persist()
    return 201, _public_report(report)


def _decide(report_id: str, data: dict) -> dict:
    report = _report(report_id)
    status = data.get("status")
    if status not in STATUSES:
        raise HttpError(400, "Status must be pending, verified, rejected, or needs_info.")
    note = (data.get("note") or "").strip()
    if len(note) > 500:
        raise HttpError(400, "Note must be 500 characters or fewer.")
    report["status"] = status
    report["analyst_note"] = note
    _persist()
    return _public_report(report)


def _victim(report_id: str, data: dict, actor: dict | None = None) -> dict:
    report = _report(report_id)
    complaint = _complaint(report["complaint_id"])
    if actor and actor["role"] != "admin" and complaint.get("submitted_by") != actor["username"]:
        raise HttpError(403, "You can only update victim assistance steps on your own verified case.")
    if report["status"] != "verified":
        raise HttpError(409, "Victim steps open after the report is verified.")
    step_id = data.get("step_id")
    step = next((item for item in report["steps"] if item["id"] == step_id), None)
    if step is None:
        raise HttpError(404, "Step not found.")
    if not isinstance(data.get("done"), bool):
        raise HttpError(400, "Field done must be true or false.")
    note = (data.get("note") or "").strip()
    if len(note) > 500:
        raise HttpError(400, "Note must be 500 characters or fewer.")
    step["done"] = data["done"]
    step["note"] = note
    if note:
        step["evidence_ref"] = put_text_object("evidence", f"{report_id}/{step_id}.txt", note)
    _persist()
    return _public_report(report)


def _lookup(data: dict, actor: dict | None = None) -> dict:
    try:
        result = lookup(data.get("identifier") or "", _view()["complaints"], _raw()["reports"])
    except ValueError as exc:
        raise HttpError(400, str(exc)) from exc
    if actor is None or actor.get("role") != "admin":
        # Protect other citizens' individual case IDs outside admin analyst view
        result["complaints"] = []
    return result


def _reset() -> dict:
    global CACHE
    existing_users = CACHE["raw"].get("users", []) if CACHE else []
    raw = {"complaints": build_seed(), "reports": [], "users": existing_users}
    view = analyze(raw["complaints"])
    raw["reports"] = initial_reports(view)
    CACHE = {"raw": raw, "view": view}
    _persist()
    _snapshot(view)
    return _overview({"role": "admin", "username": "admin"})


def _recompute() -> None:
    cache = ensure()
    cache["view"] = analyze(cache["raw"]["complaints"])
    _persist()
    _snapshot(cache["view"])


def _persist() -> None:
    cache = ensure()
    get_current_store().save(
        {
            "complaints": cache["raw"]["complaints"],
            "reports": cache["raw"]["reports"],
            "users": cache["raw"].get("users", []),
        }
    )


def get_current_store():
    global STORE
    if STORE is None:
        STORE = get_store()
    return STORE


def _snapshot(view: dict) -> None:
    if not (os.environ.get("SNAPSHOT_BUCKET") or os.environ.get("EVIDENCE_BUCKET")):
        return
    payload = {
        "as_of": view["as_of"],
        "campaigns": view["campaigns"],
        "networks": view["graph"]["networks"],
        "hubs": view["graph"]["hubs"],
    }
    put_text_object("snapshots", "latest.json", json.dumps(payload, ensure_ascii=False))


def _overview(actor: dict | None = None) -> dict:
    view = _view()
    reports = _raw()["reports"]
    complaints = view["complaints"]
    languages: dict[str, int] = {}
    risk_distribution = {"high": 0, "medium": 0, "low": 0}
    high_confidence = 0
    total_amount_inr = 0
    for complaint in complaints:
        languages[complaint["language"]] = languages.get(complaint["language"], 0) + 1
        risk = complaint["risk"]
        risk_distribution[risk["band"]] = risk_distribution.get(risk["band"], 0) + 1
        if risk["score"] >= 70 and risk["confidence"] >= 0.75:
            high_confidence += 1
        total_amount_inr += complaint["entities"].get("amount_inr") or 0

    report_counts = {
        "total": len(reports),
        "pending": sum(1 for r in reports if r["status"] == "pending"),
        "needs_info": sum(1 for r in reports if r["status"] == "needs_info"),
        "verified": sum(1 for r in reports if r["status"] == "verified"),
        "rejected": sum(1 for r in reports if r["status"] == "rejected"),
    }

    is_admin = bool(actor and actor.get("role") == "admin")
    payload: dict = {
        "as_of": view["as_of"],
        "mode": "live",
        "notice": {
            "data": "Bilingual Hindi, English, and Hinglish fraud intelligence engine.",
            "lookup": (
                "Cross-references active citizen complaints, verified cases, and the Threat "
                "Intelligence Registry alongside NPCI and bank dispute channels."
            ),
            "disclaimer": complaints[0]["risk"]["disclaimer"] if complaints else "",
        },
        "counts": {
            "complaints": len(complaints),
            "campaigns": len(view["campaigns"]),
            "networks": len(view["graph"]["networks"]),
            "hubs": len(view["graph"]["hubs"]),
            "high_confidence": high_confidence,
            "open_reports": report_counts["pending"] + report_counts["needs_info"],
            "total_amount_inr": total_amount_inr,
        },
        "languages": languages,
        "risk_distribution": risk_distribution,
        "report_counts": report_counts,
        "campaigns": view["campaigns"],
        "networks": view["graph"]["networks"] if is_admin else [
            {k: v for k, v in net.items() if k != "complaint_ids"}
            for net in view["graph"]["networks"]
        ],
        "hubs": [
            {key: value for key, value in hub.items() if key != "complaint_ids"}
            for hub in view["graph"]["hubs"]
        ],
    }

    if actor and actor.get("role") == "user":
        my_ids = {row["id"] for row in complaints if row.get("submitted_by") == actor["username"]}
        my_reports = [rep for rep in reports if rep["complaint_id"] in my_ids]
        payload["my_counts"] = {
            "complaints": len(my_ids),
            "verified_reports": sum(1 for r in my_reports if r["status"] == "verified"),
            "pending_reports": sum(1 for r in my_reports if r["status"] in {"pending", "needs_info"}),
            "steps_done": sum(
                sum(1 for step in r["steps"] if step["done"])
                for r in my_reports
                if r["status"] == "verified"
            ),
            "steps_total": sum(len(r["steps"]) for r in my_reports if r["status"] == "verified"),
        }

    return payload


def _public_complaint(row: dict) -> dict:
    report = next((item for item in _raw()["reports"] if item["complaint_id"] == row["id"]), None)
    data = {key: value for key, value in row.items() if key != "theme_hint"}
    data["report_id"] = report["id"] if report else None
    data["report_status"] = report["status"] if report else None
    return data


def _public_report(report: dict) -> dict:
    complaint = _complaint(report["complaint_id"])
    checks = verification_checks(complaint, _view()["complaints"])
    return {
        **report,
        "checks": checks,
        "suggested_status": suggested_status(checks),
        "language": complaint["language"],
        "excerpt": complaint["text"][:220],
        "full_text": complaint["text"],
        "entities": complaint["entities"],
        "risk": complaint["risk"],
        "campaign_id": complaint.get("campaign_id"),
        "campaign_theme": complaint.get("campaign_theme"),
        "submitted_by": complaint.get("submitted_by"),
    }


def _complaint(complaint_id: str) -> dict:
    found = next((item for item in _view()["complaints"] if item["id"] == complaint_id), None)
    if found is None:
        raise HttpError(404, "Complaint not found.")
    return found


def _report(report_id: str) -> dict:
    found = next((item for item in _raw()["reports"] if item["id"] == report_id), None)
    if found is None:
        raise HttpError(404, "Report not found.")
    return found


def _view() -> dict:
    return ensure()["view"]


def _raw() -> dict:
    return ensure()["raw"]


def _read_json(body) -> dict:
    if body is None or body == "" or body == b"":
        return {}
    if isinstance(body, bytes):
        body = body.decode("utf-8")
    if isinstance(body, dict):
        return body
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HttpError(400, "Body must be JSON.") from exc
    if not isinstance(data, dict):
        raise HttpError(400, "Body must be a JSON object.")
    return data


def _check_date(value: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError) as exc:
        raise HttpError(400, "Date must be YYYY-MM-DD.") from exc
    return value


def _seq(identifier: str) -> int:
    try:
        return int(identifier.rsplit("-", 1)[-1])
    except ValueError:
        return 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_OPTIONS(self) -> None:
        self._handle()

    def log_message(self, fmt: str, *args) -> None:
        print("%s - %s" % (self.log_date_time_string(), fmt % args))

    def _handle(self) -> None:
        try:
            path = urlparse(self.path).path
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            if path.startswith("/api/"):
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length) if length else b""
                headers = {k.lower(): v for k, v in self.headers.items()}
                status, payload = dispatch(self.command, self.path, raw, headers)
                encoded = b"" if status == 204 else json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self._send(status, encoded, "application/json; charset=utf-8")
                return
            static = _static_file(path)
            if static is None:
                self._send(404, b'{"error":"Not found."}', "application/json; charset=utf-8")
                return
            content_type = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
            }.get(static.suffix, "application/octet-stream")
            self._send(200, static.read_bytes(), content_type)
        except Exception:
            traceback.print_exc()
            self._send(500, b'{"error":"The request could not be completed."}', "application/json; charset=utf-8")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "content-type, authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


def _static_file(url_path: str) -> Path | None:
    rel = unquote(url_path.split("?")[0].lstrip("/")) or "index.html"
    root = FRONTEND.resolve()
    candidate = (root / rel).resolve()
    if candidate != root and root not in candidate.parents:
        return None
    if candidate.is_file():
        return candidate
    return None


def lambda_handler(event, context):
    method = "GET"
    path = "/"
    body = None
    headers: dict = {}
    if isinstance(event, dict) and "requestContext" in event:
        method = event.get("requestContext", {}).get("http", {}).get("method", method)
        path = event.get("rawPath") or event.get("path") or "/"
        query = event.get("rawQueryString")
        if query:
            path = f"{path}?{query}"
        body = event.get("body")
        headers = event.get("headers") or {}
        if event.get("isBase64Encoded") and isinstance(body, str):
            import base64

            body = base64.b64decode(body).decode("utf-8")
    elif isinstance(event, dict):
        method = event.get("method", method)
        path = event.get("path", path)
        body = event.get("body")
        headers = event.get("headers") or {}
    try:
        status, payload = dispatch(method, path, body, headers)
    except Exception:
        traceback.print_exc()
        status, payload = 500, {"error": "The request could not be completed."}
    return {
        "statusCode": status,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "access-control-allow-origin": "*",
            "access-control-allow-headers": "content-type, authorization",
            "access-control-allow-methods": "GET,POST,OPTIONS",
        },
        "body": "" if status == 204 else json.dumps(payload, ensure_ascii=False),
    }


def main() -> None:
    reload_state()
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"PAYRAKHSHAK http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
