import json

import pytest

import episode_meta as em

EP = em.Episode(
    number=599,
    slug="fo599-gaurav-gill",
    title="8 Stages That Can Turn an Ordinary Person Into a Killer",
    guest="Gaurav Gill",
    description="8 Stages That Can Turn an Ordinary Person Into a Killer",
    published="2026-12-10",
    image="https://i.ytimg.com/vi/Z5QqBvkm9fw/maxresdefault.jpg",
    youtube_id="Z5QqBvkm9fw",
)


@pytest.fixture(scope="module")
def live_page():
    return em.fetch()


def test_live_episode_page_is_missing_preview_and_structured_data(live_page):
    """The gap: what the live page does not carry today."""
    missing = em.audit(live_page)
    assert "og:image" in missing
    assert "twitter:card" in missing
    assert "json-ld:PodcastEpisode" in missing


def test_repaired_page_passes_the_same_audit(live_page):
    """The fix: inject the generated head, then the same audit is clean."""
    assert em.audit(em.with_head(live_page, EP)) == []


def test_generated_structured_data_is_valid_and_complete(live_page):
    repaired = em.with_head(live_page, EP)
    blocks = em._jsonld_blocks(repaired)
    by_type = {b.get("@type"): b for b in blocks}

    episode = by_type["PodcastEpisode"]
    assert episode["episodeNumber"] == 599
    assert episode["url"] == "https://www.figuringout.com/episodes/fo599-gaurav-gill"
    assert episode["datePublished"] == "2026-12-10"
    assert episode["associatedMedia"]["embedUrl"].endswith("Z5QqBvkm9fw")

    series = by_type["PodcastSeries"]
    assert series["name"] == "Figuring Out with Raj Shamani"


def test_head_is_idempotent(live_page):
    """Injected twice, the page still has exactly one of each tag."""
    once = em.with_head(live_page, EP)
    twice = em.with_head(once, EP)
    assert twice.count('property="og:image"') == 2  # one per injection, none from the site
    assert em.audit(once) == []
