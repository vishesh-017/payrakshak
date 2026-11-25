"""Connected fraud graph over shared complaint identifiers.

Two complaints are linked when they mention the same UPI ID, phone,
website, or app. A connected component is a suspicious network. An
identifier that touches more than one campaign is a bridge.

Mule-Hunt is not used here. Its GraphSAGE, GCN, and GATv2 models score
accounts on synthetic payment-transfer graphs. This corpus is citizen
complaints, which do not contain transfers, balances, or account nodes.
Degree plus campaign span is the signal those complaints can support.
If a real transfer graph is added later, that is the point to bring in
a GNN — on the transfer graph, not on this co-mention graph.
"""

from __future__ import annotations

import math
from collections import defaultdict

from extract import identifier_pairs

THEME_COLOR = {
    "kyc": "#0e6b56",
    "loan": "#1e4d7b",
    "investment": "#8a5a00",
    "delivery": "#8f3d1b",
    "unknown": "#78716c",
}


def build_graph(complaints: list[dict], campaigns: list[dict]) -> dict:
    campaign_of = {cid: None for cid in (c["id"] for c in complaints)}
    theme_of_campaign = {}
    for campaign in campaigns:
        theme_of_campaign[campaign["id"]] = campaign["theme"]
        for complaint_id in campaign["complaint_ids"]:
            campaign_of[complaint_id] = campaign["id"]

    members: dict[tuple[str, str], list[str]] = defaultdict(list)
    pretty: dict[tuple[str, str], str] = {}
    for complaint in complaints:
        entities = complaint["entities"]
        for key in identifier_pairs(entities):
            members[key].append(complaint["id"])
        for value in entities.get("apps", []):
            pretty[("app", value.lower())] = value
        for value in entities.get("upi_ids", []):
            pretty[("upi", value)] = value
        for value in entities.get("phones", []):
            pretty[("phone", value)] = value
        for value in entities.get("hosts", []):
            pretty[("url", value)] = value

    parent = {complaint["id"]: complaint["id"] for complaint in complaints}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(left: str, right: str) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    for complaint_ids in members.values():
        first = complaint_ids[0]
        for other in complaint_ids[1:]:
            union(first, other)

    components: dict[str, list[str]] = defaultdict(list)
    for complaint in complaints:
        components[find(complaint["id"])].append(complaint["id"])

    complaint_theme = {}
    for complaint in complaints:
        campaign_id = campaign_of.get(complaint["id"])
        complaint_theme[complaint["id"]] = theme_of_campaign.get(campaign_id, "unknown")

    networks = []
    network_of: dict[str, str | None] = {c["id"]: None for c in complaints}
    ordered_components = sorted(components.values(), key=len, reverse=True)
    for complaint_ids in ordered_components:
        if len(complaint_ids) < 2:
            continue
        network_id = f"net-{len(networks) + 1}"
        id_set = set(complaint_ids)
        keys = []
        for key, ids in members.items():
            inside = [item for item in ids if item in id_set]
            if len(inside) < 2:
                continue
            themes = sorted({complaint_theme[item] for item in inside})
            keys.append(
                {
                    "kind": key[0],
                    "value": pretty.get(key, key[1]),
                    "raw": key[1],
                    "degree": len(inside),
                    "themes": themes,
                    "cross_campaign": len([t for t in themes if t != "unknown"]) > 1,
                    "complaint_ids": inside,
                }
            )
        keys.sort(key=lambda item: (item["cross_campaign"], item["degree"]), reverse=True)
        themes = sorted({complaint_theme[item] for item in complaint_ids if complaint_theme[item] != "unknown"})
        bridges = [item for item in keys if item["cross_campaign"]]
        networks.append(
            {
                "id": network_id,
                "complaint_ids": complaint_ids,
                "themes": themes,
                "theme_labels": [_theme_label(theme) for theme in themes],
                "size": len(complaint_ids),
                "shared": [
                    {
                        "kind": item["kind"],
                        "value": item["value"],
                        "degree": item["degree"],
                        "cross_campaign": item["cross_campaign"],
                    }
                    for item in keys[:8]
                ],
                "summary": _summary(themes, bridges, keys),
            }
        )
        for complaint_id in complaint_ids:
            network_of[complaint_id] = network_id

    hubs = []
    for key, ids in members.items():
        if len(ids) < 2:
            continue
        themes = sorted({complaint_theme[item] for item in ids if complaint_theme[item] != "unknown"})
        cross = len(themes) > 1
        hubs.append(
            {
                "kind": key[0],
                "value": pretty.get(key, key[1]),
                "raw": key[1],
                "degree": len(ids),
                "themes": themes,
                "cross_campaign": cross,
                "score": len(ids) + (12 if cross else 0),
                "complaint_ids": ids,
            }
        )
    hubs.sort(key=lambda item: (-item["score"], -item["degree"], item["kind"], item["value"]))

    nodes, edges = _layout(complaints, campaigns, network_of, members, hubs, complaint_theme, campaign_of)
    return {
        "nodes": nodes,
        "edges": edges,
        "networks": networks,
        "hubs": hubs[:10],
        "network_of": network_of,
    }


def _layout(complaints, campaigns, network_of, members, hubs, complaint_theme, campaign_of):
    centroids: dict[str, tuple[float, float]] = {}
    count = max(len(campaigns), 1)
    for index, campaign in enumerate(campaigns):
        angle = -math.pi / 2 + (2 * math.pi * index / count)
        centroids[campaign["id"]] = (500 + 270 * math.cos(angle), 300 + 188 * math.sin(angle))

    positions: dict[str, tuple[float, float]] = {}
    grouped: dict[str, list[dict]] = defaultdict(list)
    noise = []
    for complaint in complaints:
        campaign_id = campaign_of.get(complaint["id"])
        if campaign_id is None:
            noise.append(complaint)
        else:
            grouped[campaign_id].append(complaint)

    for campaign_id, group in grouped.items():
        cx, cy = centroids[campaign_id]
        for index, complaint in enumerate(group):
            angle = -math.pi / 2 + (2 * math.pi * index / max(len(group), 1))
            positions[complaint["id"]] = (cx + 76 * math.cos(angle), cy + 54 * math.sin(angle))

    for index, complaint in enumerate(noise):
        positions[complaint["id"]] = (90 + index * 70, 650)

    shared_keys = {}
    for hub in hubs:
        shared_keys[(hub["kind"], hub["raw"])] = hub

    identifier_nodes = []
    fan: dict[tuple[int, int], int] = defaultdict(int)
    for key, hub in shared_keys.items():
        linked = [positions[cid] for cid in hub["complaint_ids"] if cid in positions]
        if not linked:
            continue
        x = sum(px for px, _ in linked) / len(linked)
        y = sum(py for _, py in linked) / len(linked)
        vx, vy = x - 500, y - 300
        norm = math.hypot(vx, vy) or 1
        x += 46 * vx / norm
        y += 46 * vy / norm
        bucket = (round(x / 12), round(y / 12))
        shift = fan[bucket]
        fan[bucket] += 1
        px, py = -vy / norm, vx / norm
        x += (shift - 0.5) * 18 * px
        y += (shift - 0.5) * 18 * py
        node_id = f"{key[0]}:{key[1]}"
        identifier_nodes.append(
            {
                "id": node_id,
                "kind": key[0],
                "label": hub["value"],
                "x": round(x, 1),
                "y": round(y, 1),
                "degree": hub["degree"],
                "cross_campaign": hub["cross_campaign"],
                "network_id": network_of.get(hub["complaint_ids"][0]),
                "color": "#8f3d1b" if hub["cross_campaign"] else "#1a1814",
                "complaint_ids": hub["complaint_ids"],
            }
        )

    nodes = []
    for complaint in complaints:
        x, y = positions[complaint["id"]]
        theme = complaint_theme[complaint["id"]]
        nodes.append(
            {
                "id": complaint["id"],
                "kind": "complaint",
                "label": complaint["id"],
                "x": round(x, 1),
                "y": round(y, 1),
                "theme": theme,
                "campaign_id": campaign_of.get(complaint["id"]),
                "network_id": network_of.get(complaint["id"]),
                "color": THEME_COLOR.get(theme, "#78716c"),
                "cross_campaign": False,
            }
        )
    nodes.extend(identifier_nodes)

    edges = []
    index = {node["id"]: node for node in identifier_nodes}
    for key, hub in shared_keys.items():
        target = f"{key[0]}:{key[1]}"
        if target not in index:
            continue
        for complaint_id in hub["complaint_ids"]:
            edges.append(
                {
                    "source": complaint_id,
                    "target": target,
                    "cross": hub["cross_campaign"],
                }
            )

    for campaign in campaigns:
        if campaign["id"] not in centroids:
            continue
        cx, cy = centroids[campaign["id"]]
        nodes.append(
            {
                "id": f"label:{campaign['id']}",
                "kind": "label",
                "label": campaign["label"],
                "x": round(cx, 1),
                "y": round(cy - 78, 1),
                "color": THEME_COLOR.get(campaign["theme"], "#1a1814"),
                "network_id": None,
                "cross_campaign": False,
            }
        )
    return nodes, edges


def _summary(themes: list[str], bridges: list[dict], keys: list[dict]) -> str:
    labels = [_theme_label(theme) for theme in themes] or ["Unclassified"]
    if len(labels) == 1:
        title = labels[0]
    elif len(labels) == 2:
        title = f"{labels[0]} and {labels[1]}"
    else:
        title = ", ".join(labels[:-1]) + f", and {labels[-1]}"
    if bridges:
        shown = ", ".join(_phrase(item) for item in bridges[:2])
        return f"Links {title} through {shown}."
    if keys:
        shown = ", ".join(_phrase(item) for item in keys[:2])
        return f"{title} complaints reuse {shown}."
    return f"{title} complaints are connected by shared identifiers."


def _phrase(item: dict) -> str:
    kind = {"upi": "UPI", "phone": "phone", "url": "website", "app": "app"}.get(item["kind"], item["kind"])
    return f"{kind} {item['value']}"


def _theme_label(theme: str) -> str:
    return {
        "kyc": "KYC verification",
        "loan": "loan-fee",
        "investment": "investment",
        "delivery": "delivery",
    }.get(theme, theme)
