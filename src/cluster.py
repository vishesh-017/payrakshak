"""Campaign clustering for Hindi and English complaints.

SilentStorm embeds complaints with paraphrase-multilingual-mpnet-base-v2
and clusters them with HDBSCAN. That model is about 400 MB, which is a
poor fit for a small Lambda. This module maps a Hindi lexicon onto the
same stems used by the English text and groups complaints by
average-linkage cosine similarity over that shared stem space.

UPI IDs, phones, URLs, and amounts are masked first. A mule identifier
must not glue two different stories into one campaign. Those links are
built in the fraud graph.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from extract import mask_identifiers

LEXICON = (
    ("इन्वेस्टमेंट", " invest "),
    ("प्रोसेसिंग", " process "),
    ("डिलीवरी", " deliver "),
    ("एक्सपायर", " expire "),
    ("केवाईसी", " kyc "),
    ("ट्रेडिंग", " trade "),
    ("डाउनलोड", " download "),
    ("अकाउंट", " account "),
    ("वेरिफाई", " verify "),
    ("मुनाफा", " profit "),
    ("पार्सल", " parcel "),
    ("रिफंड", " refund "),
    ("ओटीपी", " otp "),
    ("फीस", " fee "),
    ("लोन", " loan "),
    ("शेयर", " share "),
    ("कॉल", " call "),
    ("ऐप", " app "),
    ("लिंक", " link "),
)

STEMS = {
    "expired": "expire",
    "expires": "expire",
    "expiry": "expire",
    "processing": "process",
    "processed": "process",
    "fees": "fee",
    "trading": "trade",
    "trades": "trade",
    "profits": "profit",
    "investment": "invest",
    "investing": "invest",
    "investments": "invest",
    "delivery": "deliver",
    "delivered": "deliver",
    "parcels": "parcel",
}

THEME_WORDS = {
    "kyc": frozenset({"kyc", "expire", "otp"}),
    "loan": frozenset({"loan", "process", "fee"}),
    "investment": frozenset({"trade", "profit", "invest"}),
    "delivery": frozenset({"deliver", "parcel"}),
}
THEME_VOCAB = frozenset().union(*THEME_WORDS.values())

THEME_LABELS = {
    "kyc": "KYC verification",
    "loan": "Loan fee",
    "investment": "Investment",
    "delivery": "Delivery",
    "unknown": "Unclassified",
}

STOP = frozenset(
    """
    the and for that this with from your was were are been being have has had
    will would could should into over then than not but about after before
    they them their its you our his her she him who what when where how all
    any can just only also very via per app apk pin sms call called caller
    phone number account bank money paid pay payment sent send asked told said
    install installed download downloaded link message morning evening today
    again further once here there someone person claiming record page amount
    rupee rupees upi inr http https www com
    """.split()
)

_TOKEN_RE = re.compile(r"[a-z]{3,}")


def content_tokens(text: str) -> list[str]:
    masked = mask_identifiers(text).lower()
    for source, target in LEXICON:
        masked = masked.replace(source, target)
    tokens = []
    for token in _TOKEN_RE.findall(masked):
        token = STEMS.get(token, token)
        if token in STOP or len(token) < 3:
            continue
        tokens.append(token)
    return tokens


def theme_scores(text: str) -> dict[str, int]:
    counts = Counter(content_tokens(text))
    return {theme: sum(counts[word] for word in words) for theme, words in THEME_WORDS.items()}


def feature_vectors(texts: list[str]) -> list[Counter]:
    """Bag of campaign stems only.

    Generic verbs and one-off details stay out of the vector so they
    cannot glue unrelated complaints together. Identifier strings are
    already masked.
    """
    vectors: list[Counter] = []
    for text in texts:
        bag: Counter = Counter()
        for token in content_tokens(text):
            if token in THEME_VOCAB:
                bag[token] += 1
        vectors.append(bag)
    return vectors


def cluster_texts(
    texts: list[str],
    threshold: float = 0.55,
    min_cluster_size: int = 4,
) -> list[int]:
    """Return a cluster id per text. -1 means the complaint stays ungrouped."""
    vectors = feature_vectors(texts)
    count = len(vectors)
    if count == 0:
        return []

    similarity = [[0.0] * count for _ in range(count)]
    for i in range(count):
        similarity[i][i] = 1.0
        for j in range(i + 1, count):
            score = _cosine(vectors[i], vectors[j])
            similarity[i][j] = score
            similarity[j][i] = score

    clusters: dict[int, list[int]] = {i: [i] for i in range(count)}
    while len(clusters) > 1:
        ids = list(clusters)
        best_score = threshold
        best_pair: tuple[int, int] | None = None
        for left in range(len(ids)):
            for right in range(left + 1, len(ids)):
                score = _average(clusters[ids[left]], clusters[ids[right]], similarity)
                if score > best_score:
                    best_score = score
                    best_pair = (ids[left], ids[right])
        if best_pair is None:
            break
        anchor, other = best_pair
        clusters[anchor].extend(clusters.pop(other))

    labels = [-1] * count
    next_id = 0
    ordered = sorted(clusters.values(), key=len, reverse=True)
    for members in ordered:
        if len(members) < min_cluster_size:
            continue
        for index in members:
            labels[index] = next_id
        next_id += 1
    return labels


def label_theme(texts: list[str]) -> str:
    totals: Counter = Counter()
    for text in texts:
        for theme, score in theme_scores(text).items():
            totals[theme] += score
    if not totals or totals.most_common(1)[0][1] == 0:
        return "unknown"
    return totals.most_common(1)[0][0]


def _cosine(left: Counter, right: Counter) -> float:
    if not left or not right:
        return 0.0
    dot = sum(value * right.get(key, 0) for key, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _average(left: list[int], right: list[int], similarity: list[list[float]]) -> float:
    total = 0.0
    for i in left:
        for j in right:
            total += similarity[i][j]
    return total / (len(left) * len(right))
