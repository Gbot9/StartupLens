# Outreach email (newsletters, blogs, tool roundups)

Rules: 5-10 recipients, each personalised in the first line, no attachments, one link, one ask.
Never BCC a list. If they do not reply once, do not follow up more than once.

**Subject options:**
- `Portable autostart lister for Windows (open source, 7 MB) - maybe one for your tools roundup`
- `Free MIT autostart manager - submission for {{DATE}} issue`

**Body:**

Hi <FIRST NAME>,

<PERSONAL LINE - reference a specific post/issue: "Your 'cleaning up a 2 TB drive' issue from
March is the reason I built this.">

I released {{NAME}} today: a 7 MB portable autostart manager for Windows. Byte-exact matching
(BLAKE2b), reversible toggles by default, and a CLI with JSON/CSV output
(`{{NAME}}.exe --cli scan D:\Photos --json report.json`). MIT, no installer, no network code, no
telemetry.

Two things that might be interesting to your readers:

1. It only hashes files that share an exact byte size with another file, so a normal drive is
   mostly `stat` calls, not reads. 11k files / 3.5 GB scans in ~11 s here.
2. It collapses hardlinks before reporting reclaimable space, so the number it shows is the space
   you actually get back.

Repo (source + build script): {{REPO_URL}}
Direct download: {{DOWNLOAD_URL}} ({{SIZE_MB}} MB, unsigned - SHA256 in the release)

Happy to send a 60-second screen recording, a different screenshot size, or answer anything before
you decide whether it fits.

Thanks for the consistently good issues,
<YOUR NAME>

---

## Recipient shortlist (fill in before sending)

| Outlet | Why it fits | Contact route |
|---|---|---|
| gHacks | covers exactly this class of Windows utility | editorial contact form |
| MajorGeeks | mirrors portable utilities, huge SEO surface | submit-software form |
| AlternativeTo | "Czkawka alternative" search traffic lands here | add-software form |
| r/software wiki | maintainer-curated tool list | modmail |
| Portable Freeware | portable-only directory, strict but high trust | forum submission |
| Hacker News (already covered) | - | - |
| TechToolHub / TinyApps | small-tool audience | email |
| Awesome-Windows lists | 1 PR adding one line | GitHub PR |

## GitHub PR line for awesome lists

```markdown
- [{{NAME}}]({{REPO_URL}}) - Portable reversible autostart manager with Recycle-Bin-safe deletion and JSON/CSV CLI output. `MIT`
```

