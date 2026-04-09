from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urljoin

import feedparser
import httpx
from bs4 import BeautifulSoup

from app.services.events.scoring import dedupe_key, normalize_text

HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


@dataclass(slots=True)
class RawDocument:
    source_name: str
    url: str
    title: str
    published_at: datetime
    fetched_at: datetime
    raw_content: str
    parsed_content: dict[str, Any]
    dedupe_key: str
    reliability_score: float


class FeedConnector:
    def __init__(self, source_name: str, url: str, reliability_score: float) -> None:
        self.source_name = source_name
        self.url = url
        self.reliability_score = reliability_score

    async def fetch(self) -> list[RawDocument]:
        async with httpx.AsyncClient(timeout=20.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
            response = await client.get(self.url)
            response.raise_for_status()
            parsed = feedparser.parse(response.text)
            fetched_at = datetime.now(UTC)
            documents: list[RawDocument] = []
            for entry in parsed.entries:
                published_raw = entry.get("published") or entry.get("updated")
                published_at = (
                    parsedate_to_datetime(published_raw).astimezone(UTC)
                    if published_raw
                    else fetched_at
                )
                summary_html = entry.get("summary", "")
                summary_text = BeautifulSoup(summary_html, "html.parser").get_text(" ", strip=True)
                url = entry.get("link") or self.url
                title = entry.get("title", "Untitled")
                documents.append(
                    RawDocument(
                        source_name=self.source_name,
                        url=url,
                        title=title,
                        published_at=published_at,
                        fetched_at=fetched_at,
                        raw_content=summary_text,
                        parsed_content={
                            "summary": summary_text,
                            "tags": [tag["term"] for tag in entry.get("tags", []) if "term" in tag],
                        },
                        dedupe_key=dedupe_key(self.source_name, title, url, published_at),
                        reliability_score=self.reliability_score,
                    )
                )
            return documents


class TreasuryPressReleaseConnector:
    def __init__(self, source_name: str, url: str, reliability_score: float) -> None:
        self.source_name = source_name
        self.url = url
        self.reliability_score = reliability_score

    async def fetch(self) -> list[RawDocument]:
        async with httpx.AsyncClient(timeout=20.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
            response = await client.get(self.url)
            response.raise_for_status()
            fetched_at = datetime.now(UTC)
            soup = BeautifulSoup(response.text, "html.parser")
            documents: list[RawDocument] = []
            seen_urls: set[str] = set()

            for anchor in soup.find_all("a", href=True):
                href = anchor.get("href", "").strip()
                if "/news/press-releases/" not in href:
                    continue
                if href.rstrip("/").endswith("/news/press-releases"):
                    continue

                full_url = urljoin(self.url, href)
                if full_url in seen_urls:
                    continue

                title = anchor.get_text(" ", strip=True)
                if len(title) < 12:
                    continue

                parent_text = anchor.parent.get_text(" ", strip=True) if anchor.parent else title
                published_at = _extract_treasury_published_at(parent_text, fetched_at)
                documents.append(
                    RawDocument(
                        source_name=self.source_name,
                        url=full_url,
                        title=title,
                        published_at=published_at,
                        fetched_at=fetched_at,
                        raw_content=parent_text,
                        parsed_content={"summary": parent_text, "tags": ["treasury", "press_release"]},
                        dedupe_key=_stable_document_key(self.source_name, title, full_url),
                        reliability_score=self.reliability_score,
                    )
                )
                seen_urls.add(full_url)

            return documents


def default_connectors() -> list[FeedConnector | TreasuryPressReleaseConnector]:
    return [
        FeedConnector(
            source_name="Federal Reserve Press Releases",
            url="https://www.federalreserve.gov/feeds/press_all.xml",
            reliability_score=0.98,
        ),
        TreasuryPressReleaseConnector(
            source_name="U.S. Treasury Press Releases",
            url="https://home.treasury.gov/news/press-releases",
            reliability_score=0.95,
        ),
        FeedConnector(
            source_name="SEC Press Releases",
            url="https://www.sec.gov/news/pressreleases.rss",
            reliability_score=0.94,
        ),
        FeedConnector(
            source_name="CNBC Top News",
            url="https://www.cnbc.com/id/100003114/device/rss/rss.html",
            reliability_score=0.82,
        ),
        FeedConnector(
            source_name="MarketWatch Top Stories",
            url="https://feeds.marketwatch.com/marketwatch/topstories/",
            reliability_score=0.8,
        ),
        FeedConnector(
            source_name="BEA News",
            url="https://www.bea.gov/rss/news.xml",
            reliability_score=0.9,
        ),
    ]


def _stable_document_key(source_name: str, title: str, url: str) -> str:
    payload = "|".join([normalize_text(source_name), normalize_text(title), url.strip().lower()])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _extract_treasury_published_at(text: str, fallback: datetime) -> datetime:
    match = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", text)
    if not match:
        return fallback
    try:
        return datetime.strptime(match.group(1), "%B %d, %Y").replace(tzinfo=UTC)
    except ValueError:
        return fallback
