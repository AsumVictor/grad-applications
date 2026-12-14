# grad-applications

Apply to graduate school with Claude: your stories turned into a story bank, programmes and
scholarships researched and ranked for you, every checklist tracked on a dashboard, and strong
essays drafted from your own experiences in your own voice.

Six Claude skills that work on one folder in your Google Drive. Nothing to deploy and no server:
Claude is the runtime and Drive is the storage.

| Skill | What it does |
|---|---|
| [`grad-setup`](skills/grad-setup/) | Asks what you're applying for (master's and/or PhD, fields, continents, intake year, priorities) and creates your **Graduate Applications YYYY** folder with its Dashboard and Story Bank. |
| [`story-bank`](skills/story-bank/) | Reads your rough stories and turns each into a structured entry: what happened, your role, the result, themes, which prompts it fits. Asks you for the details that are missing instead of inventing them. |
| [`school-research`](skills/school-research/) | Finds programmes, summer research programmes and scholarships on each track's continents, checks your eligibility for each criterion by criterion, records facts from official pages with sources and dates, matches faculty for PhDs, ranks everything by your priorities, and prepares a folder, brief and checklist for each shortlisted programme. |
| [`tracker`](skills/tracker/) | Tells you what's due, keeps statuses and checklists current, tracks recommenders and writes their briefs. |
| [`grad-autopilot`](skills/grad-autopilot/) | Run after you upload files: finds what's new, builds your master CV data and follows your own CV template, then prepares every shortlisted programme (tailored CV PDF fitted to its page limit, checklist, brief, essay drafts and PDFs, recommender briefs) and ends with a readiness report of what only you can do. |
| [`essay-writer`](skills/essay-writer/) | Plans an essay from your best-fitting stories, has a separate writer draft it in your voice from your writing samples, has a separate critic check it (starting with a cliche check: a detector flags stock and AI-sounding phrases, the critic judges them in context and catches cliched structure and ideas), fact-checks every claim against your stories, and saves it as a Google Doc in that programme's folder. |

## How it works

1. **You write stories, roughly.** One Google Doc per experience, in any form. Add a few things you
   wrote yourself (old essays, emails) so Claude can learn your voice.
2. **Claude builds the story bank** from them: each story tagged by theme, prompt type and how well
   it fits each track. Gaps become questions for you.
3. **Claude researches** programmes and scholarships for each track and continent, and ranks them.
   A script does the ranking from your weights, so it's consistent and you can tune it.
4. **You shortlist.** Each shortlisted programme gets a folder, a brief (requirements, prompts,
   funding, faculty) and checklist items on the Dashboard.
5. **Claude drafts essays.** For each prompt it picks stories, briefs a separate writer agent with
   only what it needs (prompt, plan, story facts, programme facts, your writing samples), has a
   critic score the draft, revises, then checks every fact before saving it to your Drive.
6. **You edit and submit.** Drafts are a starting point. You make them yours and submit the
   applications yourself.

## Your Drive folder

```
Graduate Applications 2027/
├── Dashboard            Sheet: rankings per track, checklist, deadlines,
│                        scholarships, recommenders, sources, profile
├── Story Bank           Sheet: one row per story
├── 1 Raw Stories/       your stories, one Doc each (Claude only reads these)
├── 2 Writing Samples/   your own writing, for your voice (read only)
├── 3 Documents/         CV, transcript, test scores (read only)
├── 4 Masters - Computer Science/
│   └── ETH Zurich - MSc Computer Science/
│       ├── Brief
│       └── Motivation Letter v1
├── 4 PhD - Cyber Security/
│   └── Westfield University - PhD Computer Science Security/
│       ├── Brief
│       ├── Faculty Notes
│       └── Statement of Purpose v2
├── 5 Scholarships/
├── 6 Recommenders/      one brief per recommender
├── _system/             the data behind it all (JSON); leave it alone
└── _old/                replaced versions; nothing is ever deleted
```

Each thing you apply for is a **track**: a master's, a PhD, or summer research programmes (paid
fellowships and internships for current students, e.g. a summer research fellowship in a CS
department). Applying for a master's and a PhD in different fields? Each is a **track** with its own continents,
priorities, rankings and folder. Stories, documents, recommenders and scholarships are shared.

## What you need

- A paid Claude plan (skills and connectors need one).
- Google Drive connected to Claude.
- Your stories, and ideally a CV and a few pieces of your own writing.

## Install

1. Download this repo (green **Code** button, **Download ZIP**) and extract it, or clone it.
2. Make one ZIP per skill: run `python tools/package.py` (creates `dist/*.zip`), or compress each
   folder under `skills/` yourself.
3. Turn on code execution in Claude's settings (the skills run Python scripts), then upload the six
   ZIPs as skills in Claude's skills settings.
4. Connect **Google Drive** in Claude's connector settings.

**Claude Code:** copy the six folders under `skills/` into `~/.claude/skills/` and
`pip install openpyxl reportlab`. Claude Code needs a Google Drive MCP server for Drive; without one, the
skills can use a local folder with the same layout.

## Start

> Set up my grad school applications

Then add your stories and writing samples to the folders it creates, and:

> Build my story bank

> Find PhD programmes for my cyber security track

> I uploaded my stuff

> What's due this week?

> Write the statement of purpose for Westfield

## Automatic, as far as Claude can be

Claude can't react to a file landing in Drive by itself. Say "I uploaded my stuff" after adding
files, or accept the autopilot's offer of a daily or weekly scheduled check. Either way, it only
processes what's new or changed since the last run.

## Rules the skills follow

- **Your originals are read-only.** Raw stories, writing samples and documents are never edited or
  moved.
- **Nothing is deleted.** Drive's connector can't edit a file's content, so every update writes a
  new file and moves the old one into `_old`.
- **No invented facts.** Essays use only what's in your stories and the programme's official pages.
  Missing details become questions for you.
- **Eligibility is checked, not assumed.** Every criterion (study level, graduation timing, years
  of study, nationality, GPA) is recorded from the official page and checked against your facts.
  Programmes you can't apply to are excluded from the ranking, with the reason shown.
- **Every fact has a source** and the date it was checked. Old facts get flagged for re-checking.
- **Your CV template is followed strictly.** Give your own template once; every tailored CV keeps
  its headings, order, entry layout, date style and font. Tailoring only picks which entries go in,
  and long CVs are cut to the page limit, never shrunk.
- **You submit.** The skills never submit an application or send an email for you.
- **AI policies are respected.** If a programme forbids AI-written statements, the essay-writer
  won't draft one, and offers help the policy allows instead.

More in [docs/how-it-works.md](docs/how-it-works.md), [docs/drive-limits.md](docs/drive-limits.md)
and [docs/privacy-and-integrity.md](docs/privacy-and-integrity.md).

## Development

All skills share one CLI, [`shared/grad.py`](shared/grad.py), and one Drive guide,
[`shared/drive.md`](shared/drive.md). Edit them only in `shared/`, then copy them into the skills:

```
python tools/sync_shared.py
python -m pytest -q
python tools/package.py
```

`examples/` holds a fictional applicant (made-up schools and links) for trying the CLI:

```
python shared/grad.py --state /tmp/demo init --profile examples/setup-answers.json
python shared/grad.py --state /tmp/demo upsert program --json examples/programs.json
python shared/grad.py --state /tmp/demo rank
python shared/grad.py --state /tmp/demo render --out /tmp/demo-render
```

## License

[MIT](LICENSE). Not affiliated with or endorsed by Anthropic.
