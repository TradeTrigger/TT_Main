from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable
from datetime import UTC, datetime


CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "macro": ("cpi", "ppi", "jobs", "employment", "gdp", "ism", "inflation"),
    "monetary_policy": ("fomc", "fed", "rate", "yield", "dot plot", "treasury"),
    "tariff_trade": ("tariff", "trade", "duty", "export control", "sanction"),
    "geopolitics": ("war", "conflict", "summit", "missile", "security"),
    "earnings_guidance": ("earnings", "guidance", "outlook", "quarter", "revenue"),
    "regulation": ("approval", "regulation", "antitrust", "policy", "rule"),
    "ai_semiconductor": ("ai", "chip", "semiconductor", "gpu", "memory"),
    "power_infrastructure": ("grid", "power", "nuclear", "utility", "datacenter"),
    "defense": ("defense", "aerospace", "weapon", "contract"),
    "biotech": ("drug", "trial", "fda", "biotech", "pharma"),
    "energy_raw_materials": ("oil", "gas", "gold", "copper", "lithium", "uranium"),
    "logistics_supply_chain": ("shipping", "freight", "container", "supply chain", "logistics"),
}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def keyword_hit_count(text: str, keywords: tuple[str, ...]) -> int:
    return sum(1 for keyword in keywords if _contains_keyword(text, keyword))


def classify_event(title: str, body: str) -> str:
    haystack = normalize_text(f"{title} {body}")
    best_category = "macro"
    best_hits = 0
    priority = {
        "ai_semiconductor": 3,
        "power_infrastructure": 3,
        "defense": 3,
        "energy_raw_materials": 3,
        "earnings_guidance": 1,
        "macro": 1,
    }
    for category, keywords in CATEGORY_RULES.items():
        hits = keyword_hit_count(haystack, keywords)
        if hits > best_hits:
            best_category = category
            best_hits = hits
            continue
        if hits == best_hits and hits > 0:
            if priority.get(category, 2) > priority.get(best_category, 2):
                best_category = category
    if best_hits > 0:
        return best_category
    return "macro"


def cluster_key(category: str, title: str) -> str:
    normalized = normalize_text(title)
    digest = hashlib.sha256(f"{category}:{normalized}".encode("utf-8")).hexdigest()
    return digest[:24]


def novelty_score(prior_hits: int, hours_since_last_seen: float) -> float:
    freshness = min(1.0, max(0.0, hours_since_last_seen / 48.0))
    repetition_penalty = 1.0 / math.sqrt(max(prior_hits, 1))
    return round(max(0.05, min(1.0, freshness * repetition_penalty)), 4)


def directness_score(title: str, body: str) -> float:
    haystack = normalize_text(f"{title} {body}")
    explicit_terms = sum(
        1
        for term in ("guidance", "official", "announced", "approval", "export control", "rate")
        if term in haystack
    )
    market_terms = sum(1 for term in ("nvda", "qqq", "smh", "soxx", "yield", "dxy") if term in haystack)
    return round(min(1.0, 0.2 + explicit_terms * 0.15 + market_terms * 0.1), 4)


def surprise_score(title: str, body: str) -> float:
    haystack = normalize_text(f"{title} {body}")
    surprise_terms = sum(
        1 for term in ("unexpected", "beats", "misses", "shock", "surge", "cuts", "halt") if term in haystack
    )
    return round(min(1.0, 0.15 + surprise_terms * 0.14), 4)


def persistence_score(category: str, body: str) -> float:
    baseline = {
        "macro": 0.55,
        "monetary_policy": 0.78,
        "tariff_trade": 0.82,
        "geopolitics": 0.72,
        "earnings_guidance": 0.48,
        "regulation": 0.68,
        "ai_semiconductor": 0.74,
        "power_infrastructure": 0.76,
        "defense": 0.66,
        "biotech": 0.44,
        "energy_raw_materials": 0.63,
        "logistics_supply_chain": 0.6,
    }
    body_bonus = 0.08 if "multi-year" in normalize_text(body) or "structural" in normalize_text(body) else 0.0
    return round(min(1.0, baseline.get(category, 0.5) + body_bonus), 4)


def market_confirmation_score(moves: Iterable[float]) -> float:
    magnitudes = [abs(move) for move in moves]
    if not magnitudes:
        return 0.0
    avg_move = sum(magnitudes) / len(magnitudes)
    return round(min(1.0, avg_move / 2.5), 4)


def dedupe_key(source_name: str, title: str, url: str, published_at: datetime) -> str:
    payload = "|".join(
        [
            normalize_text(source_name),
            normalize_text(title),
            url.strip().lower(),
            published_at.astimezone(UTC).isoformat(),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _contains_keyword(text: str, keyword: str) -> bool:
    normalized_keyword = normalize_text(keyword)
    pattern = rf"(?<![a-z0-9]){re.escape(normalized_keyword)}(?![a-z0-9])"
    return re.search(pattern, text) is not None
