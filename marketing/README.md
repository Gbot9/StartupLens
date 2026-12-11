# {{NAME}} v{{VERSION}} - launch pack

Everything in this folder is **copy-paste ready for today's build**. `automation\marketing.ps1`
regenerates `marketing/out/*.md` with the real version, size, SHA256 and benchmark table, so
never paste from the templates directly.

## Posting order (one day, no spam)

| When | Where | File | Why this order |
|---|---|---|---|
| T-1 day | GitHub repo alone | - | Repo must exist, look finished, and have a release before any traffic |
| 09:00 | Hacker News (Show HN) | `show-hn.md` | Highest ceiling; 2-4 h of comments need your attention |
| 11:00 | r/software | `reddit-software.md` | General audience, tolerant of self-promo with a real tool |
| 13:00 | r/Windows11 | `reddit-windows11.md` | OS-specific, screenshot-driven |
| 15:00 | r/DataHoarder | `reddit-datahoarder.md` | The people who actually have 40 TB and 3 copies of everything |
| 17:00 | r/opensource | `reddit-opensource.md` | Source-first framing, MIT, "read the code" |
| 18:00 | X / Mastodon thread | `x-thread.md` | Points back at the repo; keep it to 5 posts |
| Day 2 | Product Hunt | `product-hunt.md` | Needs a ship date + 3 assets; do not launch the same day as HN |
| Day 3 | dev.to / Medium | `devto-article.md` | Evergreen SEO: "how duplicate detection actually works" |
| Day 4 | Newsletter/blog outreach | `outreach-email.md` | 5-10 hand-picked emails, not a blast |

Rules that keep accounts alive: **reply to every comment for the first 3 hours**, never post the
same link to two subreddits in the same hour, and never claim a benchmark you did not run.

## Facts you may quote (regenerate before posting)

- Version {{VERSION}}, built {{DATE}}
- Portable exe, **{{SIZE_MB}} MB**, no installer, no admin, no telemetry
- SHA256 `{{SHA256}}`
- {{PLATFORM}}, {{LICENSE}}

## Benchmarks

{{BENCH_TABLE}}

## Assets

| File | Use |
|---|---|
| `docs/screenshot.png` (1256×799) | Reddit, Product Hunt gallery, dev.to hero |
| `docs/icon.png` (1256×799) | Product Hunt thumbnail, favicons |
| `marketing/out/LINKS.md` | Canonical URLs + quotable facts |

Re-shoot the screenshot after UI changes: `python assets\shot.py --exe`
