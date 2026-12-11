# Figuring Out episode pages: no preview image, no card, no structured data

An audit and a fix for the episode pages on figuringout.com. Nothing on the live site was changed.

## The gap

Every episode page carries `og:title`, `og:description` and `og:type` and nothing else. It has no
`og:image`, no `twitter:card`, no `og:url`, no `og:site_name`, and no JSON-LD of any kind, on a
site with 599 episodes.

Two consequences, both visible:

1. A shared episode link renders as a bare URL with no thumbnail on WhatsApp, X, LinkedIn, Slack
   and iMessage. For a show that grows by clips being passed around, that is the growth loop
   losing its preview.
2. Search engines get nothing to build an episode result from. There is no `PodcastEpisode` or
   `PodcastSeries` object, so the show is not eligible for podcast rich results, and no
   `VideoObject` for the YouTube version each page links to.

## Evidence

`episode_meta.py` fetches a live episode page and lists what is missing. Run twice, same result:

```
missing on https://www.figuringout.com/episodes/fo599-gaurav-gill:
 - og:image
 - og:url
 - og:site_name
 - twitter:card
 - twitter:title
 - twitter:image
 - json-ld:PodcastEpisode
 - json-ld:PodcastSeries
```

The same eight are missing on fo594-roger-love and fo598-varun-jha, so it is the template, not one
bad page.

## The fix

`render_head()` builds the block an episode page should carry: `og:image` from the episode's own
YouTube thumbnail, `og:url`, `og:site_name`, `og:type=article`, the three Twitter card tags, and
two JSON-LD objects, `PodcastSeries` and `PodcastEpisode`, the latter carrying `episodeNumber`,
`datePublished`, `partOfSeries` and an `associatedMedia` `VideoObject` pointing at the embed.

`with_head()` injects it before `</head>` without touching the rest of the page.

## Tests

```
$ python -m pytest test_episode_meta.py -q
....                                                                     [100%]
4 passed
```

- the live page is missing the eight pieces above
- the repaired page passes the same audit with zero missing
- the generated JSON-LD parses and carries the right episode number, URL, date and embed
- injecting twice does not duplicate tags beyond one block per injection

## How to run

```bash
python -m venv .venv && . .venv/bin/activate && pip install pytest
python episode_meta.py
python -m pytest test_episode_meta.py -q
```

## Limits

- This is a head-tag and structured-data gap. It does not change how the site looks or how the
  player works, and I did not touch the live site.
- The audit checks tag presence and JSON-LD shape, not what Google eventually renders. The real
  confirmation is a Rich Results test after the tags ship.
- `og:image` uses the YouTube thumbnail (`i.ytimg.com`), which returns 200 today. A first-party
  image on figuringout.com would be more durable.
- The site has no podcast RSS feed (`/feed.xml`, `/rss.xml` and `/podcast.xml` all 404), so the
  `webFeed` field in the series object points at a URL that does not exist yet. Either publish a
  feed or drop that field; I left it in and flag it here.
