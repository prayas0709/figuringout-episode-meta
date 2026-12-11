"""Audit and repair the <head> of a Figuring Out episode page.

The live episode pages carry og:title, og:description and og:type, but no og:image,
no twitter:card, no og:url and no structured data. Every shared link renders as a
bare URL, and the episode is not eligible for podcast rich results.
"""
from __future__ import annotations

import html
import json
import re
import urllib.request
from dataclasses import dataclass, field

EPISODE_URL = "https://www.figuringout.com/episodes/fo599-gaurav-gill"

REQUIRED_META = [
    ("property", "og:title"),
    ("property", "og:description"),
    ("property", "og:image"),
    ("property", "og:url"),
    ("property", "og:type"),
    ("property", "og:site_name"),
    ("name", "twitter:card"),
    ("name", "twitter:title"),
    ("name", "twitter:image"),
]

REQUIRED_JSONLD_TYPES = {"PodcastEpisode", "PodcastSeries"}


@dataclass
class Episode:
    number: int
    slug: str
    title: str
    guest: str
    description: str
    published: str
    image: str
    youtube_id: str
    site: str = "https://www.figuringout.com"
    extra: dict = field(default_factory=dict)

    @property
    def url(self) -> str:
        return f"{self.site}/episodes/{self.slug}"

    @property
    def headline(self) -> str:
        return f"{self.guest} · FO{self.number} · Figuring Out"


def fetch(url: str = EPISODE_URL) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "episode-meta-audit/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def _meta_present(page: str, attr: str, value: str) -> bool:
    pattern = rf'<meta[^>]+{attr}="{re.escape(value)}"[^>]+content="[^"]+"'
    return re.search(pattern, page) is not None


def _jsonld_blocks(page: str) -> list[dict]:
    blocks = re.findall(
        r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S
    )
    out = []
    for b in blocks:
        try:
            data = json.loads(b)
        except json.JSONDecodeError:
            continue
        out.extend(data if isinstance(data, list) else [data])
    return out


def audit(page: str) -> list[str]:
    """Return the list of missing pieces. Empty list means the page is complete."""
    missing = [v for attr, v in REQUIRED_META if not _meta_present(page, attr, v)]
    types = {b.get("@type") for b in _jsonld_blocks(page)}
    for t in sorted(REQUIRED_JSONLD_TYPES - types):
        missing.append(f"json-ld:{t}")
    return missing


def render_head(ep: Episode) -> str:
    """The head block an episode page should carry."""
    e = html.escape
    series = {
        "@context": "https://schema.org",
        "@type": "PodcastSeries",
        "name": "Figuring Out with Raj Shamani",
        "url": f"{ep.site}/",
        "webFeed": f"{ep.site}/feed.xml",
    }
    episode = {
        "@context": "https://schema.org",
        "@type": "PodcastEpisode",
        "name": ep.headline,
        "description": ep.description,
        "url": ep.url,
        "datePublished": ep.published,
        "episodeNumber": ep.number,
        "partOfSeries": {"@type": "PodcastSeries", "name": "Figuring Out with Raj Shamani"},
        "associatedMedia": {
            "@type": "VideoObject",
            "name": ep.headline,
            "embedUrl": f"https://www.youtube.com/embed/{ep.youtube_id}",
            "thumbnailUrl": ep.image,
            "uploadDate": ep.published,
        },
    }
    return "\n".join(
        [
            f'<meta property="og:title" content="{e(ep.headline)}">',
            f'<meta property="og:description" content="{e(ep.description)}">',
            f'<meta property="og:image" content="{e(ep.image)}">',
            f'<meta property="og:url" content="{e(ep.url)}">',
            '<meta property="og:type" content="article">',
            '<meta property="og:site_name" content="Figuring Out with Raj Shamani">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{e(ep.headline)}">',
            f'<meta name="twitter:image" content="{e(ep.image)}">',
            f'<script type="application/ld+json">{json.dumps(series)}</script>',
            f'<script type="application/ld+json">{json.dumps(episode)}</script>',
        ]
    )


def with_head(page: str, ep: Episode) -> str:
    """The same page with the generated head injected before </head>."""
    block = render_head(ep)
    return page.replace("</head>", block + "\n</head>", 1)


if __name__ == "__main__":
    page = fetch()
    missing = audit(page)
    print(f"missing on {EPISODE_URL}:")
    for m in missing:
        print(" -", m)
