"""Persistence for complaints and reports.

The local file is the default. When COMPLAINTS_TABLE is set, the same
records go to DynamoDB, and notes can be copied to S3.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def state_path() -> Path:
    override = os.environ.get("PAYRAKH_STATE")
    if override:
        return Path(override)
    return ROOT / "data" / "state.json"


class LocalStore:
    def load(self) -> dict | None:
        path = state_path()
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, data: dict) -> None:
        path = state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


class DynamoStore:
    def __init__(self) -> None:
        import boto3

        resource = boto3.resource("dynamodb")
        self.complaints = resource.Table(os.environ["COMPLAINTS_TABLE"])
        self.reports = resource.Table(os.environ["REPORTS_TABLE"])

    def load(self) -> dict | None:
        complaints = _scan(self.complaints)
        reports = _scan(self.reports)
        if not complaints and not reports:
            return None
        return {"complaints": complaints, "reports": [_restore_report(item) for item in reports]}

    def save(self, data: dict) -> None:
        existing_c = {item["id"] for item in _scan(self.complaints)}
        existing_r = {item["id"] for item in _scan(self.reports)}
        keep_c = set()
        keep_r = set()
        for complaint in data["complaints"]:
            self.complaints.put_item(Item=to_dynamo(complaint))
            keep_c.add(complaint["id"])
        for report in data["reports"]:
            self.reports.put_item(Item=to_dynamo(report))
            keep_r.add(report["id"])
        for item_id in existing_c - keep_c:
            self.complaints.delete_item(Key={"id": item_id})
        for item_id in existing_r - keep_r:
            self.reports.delete_item(Key={"id": item_id})


def to_dynamo(value):
    """Drop empty strings. DynamoDB rejects them, and the UI treats a missing note as blank."""
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            child = to_dynamo(item)
            if child in ("", None) or child == [] or child == {}:
                continue
            cleaned[key] = child
        return cleaned
    if isinstance(value, list):
        return [to_dynamo(item) for item in value if item not in ("", None)]
    if isinstance(value, float):
        return str(value)
    return value


def _restore_report(item: dict) -> dict:
    item.setdefault("analyst_note", "")
    for step in item.get("steps", []):
        step.setdefault("note", "")
        step.setdefault("evidence_ref", "")
        step.setdefault("done", False)
    return item


def get_store():
    if os.environ.get("COMPLAINTS_TABLE") and os.environ.get("REPORTS_TABLE"):
        return DynamoStore()
    return LocalStore()


def put_text_object(prefix: str, name: str, text: str) -> str:
    """Write an evidence note or snapshot locally, or to S3 when a bucket is set."""
    bucket = os.environ.get("EVIDENCE_BUCKET") if prefix.startswith("evidence") else os.environ.get("SNAPSHOT_BUCKET")
    if bucket is None:
        bucket = os.environ.get("SNAPSHOT_BUCKET") or os.environ.get("EVIDENCE_BUCKET")
    key = f"{prefix.strip('/')}/{name}"
    if bucket:
        import boto3

        boto3.client("s3").put_object(
            Bucket=bucket,
            Key=key,
            Body=text.encode("utf-8"),
            ContentType="text/plain; charset=utf-8",
        )
        return f"s3://{bucket}/{key}"

    path = state_path().parent / prefix / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)


def _scan(table) -> list[dict]:
    items: list[dict] = []
    kwargs: dict = {}
    while True:
        response = table.scan(**kwargs)
        items.extend(response.get("Items", []))
        last = response.get("LastEvaluatedKey")
        if not last:
            return items
        kwargs["ExclusiveStartKey"] = last
