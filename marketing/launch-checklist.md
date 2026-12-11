# Launch checklist

Copy of the operating plan. Tick items in order; do not skip preparation to "just post".

## T-1 day (do not post anything yet)

- [ ] `python tests/test_scanner.py` -> 8/8 pass
- [ ] `.\build.ps1` -> `dist\StartupLens.exe` + zip + `SHA256SUMS.txt`
- [ ] `python assets\shot.py --exe` -> refresh `docs/screenshot.png`
- [ ] `.\automation\marketing.ps1 -Check` -> no unresolved tokens
- [ ] `.\automation\publish.ps1 -Visibility public` -> repo + release live
- [ ] Open the release page in a private window: does the exe download without login? (yes/no)
- [ ] Download the exe on a second machine and run it (SmartScreen path included)
- [ ] README renders: icon, screenshot, badges, no broken relative links
- [ ] Repo has: description, 10 topics, LICENSE, CHANGELOG, ROADMAP, `docs/`

## T-0 (launch day)

- [ ] 08:30 - final `gh release view v{{VERSION}}` sanity check
- [ ] 09:00 - Show HN (`show-hn.md`); stay in the thread for 3 h, answer everything
- [ ] 11:00 - r/software
- [ ] 13:00 - r/Windows11 (screenshot post, link in body not title)
- [ ] 15:00 - r/DataHoarder (numbers-first framing)
- [ ] 17:00 - r/opensource (engineering framing)
- [ ] 18:00 - X/Mastodon thread (`x-thread.md`)
- [ ] Log reactions hourly: stars, downloads, upvotes, comments needing answers

## T+1

- [ ] Reply to every unresolved comment (not "thanks" - substance)
- [ ] Fix anything reported as broken within hours, ship a patch release
      (`.\automation\publish.ps1 -Version 1.0.1`)
- [ ] Product Hunt launch (`product-hunt.md`) - separate day from HN

## T+2..T+7

- [ ] Publish dev.to article
- [ ] Send 5-10 outreach emails (`outreach-email.md`)
- [ ] PR the one-line entry to 2-3 awesome-windows / awesome-privacy lists
- [ ] Open the issues that came in as your roadmap, close duplicates
- [ ] Write the weekly numbers into a CSV

## Never do

- Post the same link in two subreddits within an hour
- Ask for upvotes, or use alt accounts
- Claim numbers you did not measure on your own machine
- Ship a "test release" to the repo people are looking at
- Argue in comments - answer once, factually, then stop

## Rollback

```powershell
gh release delete v{{VERSION}} --repo <owner>/{{NAME}} --yes
gh repo delete <owner>/{{NAME}} --yes      # nuclear, deletes the whole repo
```
