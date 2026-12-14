# How it works

## Where the data lives

The real data is four JSON files in `_system`:

| File | Holds |
|---|---|
| `profile.json` | Applicant basics, intake year, tracks (level, field, continents, countries, weights), budget, constraints, style rules, writing sample list, Drive folder IDs |
| `stories.json` | The story bank |
| `programs.json` | Programmes, scholarships and checklist items |
| `people.json` | Recommenders and their assignments |

The Dashboard and Story Bank sheets are **views** rebuilt from these files every time something
changes. Why not keep the data in the Sheets? Because the Drive connector can't edit a Sheet's
cells, only replace the whole file, and reading a Sheet back gives text that isn't reliable enough
to rebuild data from. JSON read and written whole is exact. Hand edits to the Dashboard's Status and
Notes columns are read back before each rebuild, so those still work.

## One run, step by step

1. Find the root folder and `_system` in Drive.
2. Read the JSON files the skill needs and save them to a local working folder.
3. Run `grad.py` commands on that folder: upsert, set, rank, checklist, validate.
4. Upload the changed JSON files (new file first, then the old one moves to `_system/_old`).
5. Render and upload the Dashboard and Story Bank the same way.

## Why scripts for some parts

Claude gathers facts and makes judgements (fit, reputation). `grad.py` does what must come out the
same every time: ranking from weights, deadline maths, checklist generation, validation, rendering
and essay checks. That makes the ranking explainable (each programme's `score_breakdown` shows
every component) and testable.

## Ranking

Each track has six weighted components: funding, research fit, cost, reputation, location and
deadline. Defaults differ by level (funding first for master's, fit first for PhDs) and the
applicant's priorities shift them. Unknown funding uses a regional prior (a US PhD of unknown
funding is probably funded; a master's probably isn't) until research confirms it. Closed
programmes and, if the applicant needs full funding, unfunded ones are excluded but still listed
with the reason. Full details: `skills/school-research/references/research-rubric.md`.

## Tailored CVs

`cv.json` holds the master CV as structured entries, each with a kind (research, work, teaching,
leadership, volunteer) and tags. For a programme, `grad.py cv` scores each entry by how many tags
match the programme's `cv_focus`, weighted by kind for the track (research counts most for PhD and
summer research), picks the best, and renders a PDF. If the PDF is over the page limit, it removes
the least relevant content (a project, an award, a bullet, an entry) and renders again. It never
shrinks the type below 10 pt.

If the applicant gave their own CV template, the template spec in `cv.json` fixes the section
headings and order, entry layout, dates, header and font; tailoring only fills it.

## Eligibility

Each programme stores its eligibility criteria as rules (`study_level_in`, `graduation_not_before`,
`min_years_completed`, `nationality_in`, `min_gpa` and others) and the profile stores the applicant's
facts (study level, start, expected graduation, enrollment, GPA). `grad.py eligibility` checks one
against the other: `yes`, `no` with the failing criterion, or `check` when a fact is missing or a
criterion needs a human decision. Ranking excludes `no`. Relative rules are turned into dates when
recorded, so "graduate the year after the fellowship or later" for a 2027 fellowship becomes
"graduation on or after 2028-01-01".

## The essay pipeline

```
story bank ──► plan (anchor + supporting stories, structure)
                 │
programme facts ─┤
writing samples ─┤
                 ▼
             writer agent ──► draft ──► essay-check ──► critic agent
                 ▲                                        │
                 └──────────── fixes ◄────────────────────┘
                                 │
                                 ▼
                 fact check against stories ──► Google Doc vN
```

The critic starts with a cliche check. `grad.py cliches` matches the draft against the patterns in
`shared/cliches.json` (openings, empty claims, AI-sounding words, filler, closings), giving each
hit's line and context. The critic then decides which hits are real in context, drops false
alarms, and looks for what a word list can't see: the predictable arc, generic praise of the
university, generic lessons learned. Every confirmed cliche gets a replacement taken from the
applicant's own story facts.

The writer sees only its brief: no web, no other essays, no unrelated stories. The critic never
sees the plan or samples, so it judges the draft as a reader would. Claude itself does the final
fact check, because the writer and critic can both miss an invented detail.
