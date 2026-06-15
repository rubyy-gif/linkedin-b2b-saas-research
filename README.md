# LinkedIn Organic Content Strategy for B2B SaaS

A local research workspace for collecting, organizing, and synthesizing high-signal material on LinkedIn organic growth for B2B SaaS companies—founder-led content, employee advocacy, demand creation, and pipeline-adjacent storytelling.

## Project structure

```
.
├── README.md
└── research/
    ├── sources.md              # Curated expert index with annotations
    ├── linkedin-posts/         # Saved posts, carousels, and feed examples
    ├── youtube-transcripts/    # Video/podcast transcripts and talk notes
    └── other/                  # Articles, newsletters, swipe files, misc.
```

| Path | Purpose |
|------|---------|
| `research/sources.md` | Starting index of 10 LinkedIn/B2B content experts and why each is worth studying |
| `research/linkedin-posts/` | Raw examples of high-performing LinkedIn content to pattern-match |
| `research/youtube-transcripts/` | Long-form explanations and interviews transcribed for search and synthesis |
| `research/other/` | Everything else (PDFs, newsletter issues, competitive notes, drafts) |

## Experts in `research/sources.md`

The source list prioritizes practitioners who have publicly demonstrated LinkedIn-led B2B growth—not generic "growth hacking" accounts:

1. **Justin Welsh** — Solo creator systems and repeatable LinkedIn cadence  
2. **Lara Acosta** — Personal brand, carousels, and LinkedIn-native storytelling  
3. **Nick Bennett** — B2B demand and founder-led GTM on LinkedIn  
4. **Amanda Natividad** — Zero-click content and audience-first B2B narrative  
5. **Chris Walker** — Dark social, revenue-oriented organic, buyer-centric GTM  
6. **Katelyn Bourgoin** — Customer research and messaging clarity for posts  
7. **Alex Hormozi** — Hooks, offers, and high-volume educational content  
8. **Kevan Lee** — Content ops and sustainable distribution for SaaS  
9. **Ross Simmonds** — B2B content strategy and distribute-once workflows  
10. **Sahil Bloom** — Framework-driven educational storytelling  

See [research/sources.md](research/sources.md) for full annotations and usage notes.

## Suggested workflow

1. Pick 2–3 experts closest to your stage (solo founder vs. small marketing team vs. enterprise SaaS).  
2. Drop artifacts into the matching `research/` subfolder as you find them.  
3. Tag each file with date and topic in the filename (e.g. `2026-06-welsh-carousel-hooks.md`).  
4. Periodically synthesize patterns: hooks, post formats, CTAs, and posting frequency.

## Troubleshooting: Windows terminal and PATH issues

On some Windows setups—especially fresh installs, locked-down corporate machines, or environments where Node/Python/Git are installed but not on `PATH`—local terminals fail with errors like:

- `'node' is not recognized as an internal or external command`
- `'git' is not recognized...`
- Empty or silent shell output when running basic commands
- PowerShell execution policy blocking scripts

**What we did:** Instead of fighting the local shell, project scaffolding and file creation were done through **Cursor's native Composer (Agent) interface**, which writes files directly to the workspace without relying on your machine's terminal `PATH`.

| Approach | When to use it |
|----------|----------------|
| **Cursor Composer / Agent** | Create folders, files, and README updates; bulk edits; research project bootstrap |
| **Cursor integrated terminal** | Run installs and scripts after `PATH` is fixed |
| **Fix `PATH` (optional)** | Add install locations (e.g. `C:\Program Files\nodejs\`, Git `cmd\`) via *System Properties → Environment Variables* |

**Composer bypass checklist:**

1. Ask the agent to create or edit files by path (e.g. `research/sources.md`)—no shell required.  
2. Use the file explorer in Cursor to verify folders and files appeared under the project root.  
3. Reserve the terminal for `git`, package managers, and scripts once tools are on `PATH` or use full paths to executables.  
4. If a command returns no output in Agent mode, prefer file-write tools or Cursor's UI over repeated shell retries.

This repo was initialized using that Composer-first workflow so the research layout is usable even when the Windows terminal is misconfigured.

## License

Private research project—add a license if you plan to share or publish derivatives.
