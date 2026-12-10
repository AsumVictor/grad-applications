---
name: school-research
description: "Research graduate programmes and scholarships that match my profile, tracks and continents, rank them by funding, fit, cost, location and deadlines, and build each programme's checklist and brief in my Google Drive. Use when I ask to find schools, programmes, scholarships, professors to work with, or to re-rank or re-check them."
---

# School research

Find programmes and scholarships for each track, record verified facts with sources, rank them,
and prepare a folder, brief and checklist for the ones the user shortlists.

Read `references/drive.md`, `references/programme-schema.md` and `references/research-rubric.md`
before starting. `references/scholarships.md` lists starting points by continent.

## 1. Load

Read `profile.json`, `programs.json` and `stories.json` (references/drive.md). Note each track's
level, field, continents, countries and weights, the intake year, the budget and constraints.
Read the story bank and the CV in **3 Documents** (if present) to know the applicant's research
interests and strengths: they decide fit.

## 2. Plan the search

Say in one line per track what you will search for (e.g. "PhD Cyber Security in North America and
Europe, intake 2027, funded, around LLM security and systems"). Then search.

Scale: about 15 to 25 candidate programmes per track on a first run, then the user shortlists.
When the Agent tool is available and a track covers more than one continent, run one research
subagent per continent in parallel. Give each the track, the profile facts it needs (not the whole
state), the schema and rubric files, and ask for a JSON list of programmes in the schema. Check
their output before saving: every fact needs a source.

## 3. Research rules

- **Official pages only for facts the user acts on**: deadlines, fees, fee waivers, requirements,
  essay prompts and limits, funding terms, eligibility. Rankings sites and blogs can suggest
  candidates, never supply these facts.
- **The right cycle.** A deadline counts only if the page says it is for the intake year. If the
  page still shows last cycle's date, leave `deadline` empty and write
  `deadline_note: "2026 intake was 2025-12-15; 2027 date not published yet"`.
- Each fact gets a source: `{"url", "checked": today, "about"}`. Several facts can share one.
- Record what you could not find as `unknown`, never a guess. Funding `unknown` is ranked with a
  regional prior (see rubric) until confirmed.
- Note the programme's **AI-use policy** for application materials when the page states one
  (`ai_policy`), since the essay-writer must respect it.
- Convert costs to USD per year with today's rate and say so in `cost.note`.
- Scholarships: start from references/scholarships.md for the track's continents and the user's
  nationality, then search for programme-specific and university scholarships. Check eligibility
  against nationality, level and field; set `eligible` to `yes`, `check` or `no`, and link each
  scholarship to the programmes it can fund (`linked_programs`).

### PhD tracks: faculty fit

For PhDs, fit is about people. For each candidate programme, find two to four faculty whose papers
from the last three years overlap with the applicant's work and interests (from the story bank and
CV). Record them in `fit.faculty` with a paper link and one line on the overlap. Programmes with
no matching faculty get `fit.score` 2 or lower, however famous. In Europe, many PhDs are advertised
positions: search the university's vacancy pages and job portals (EURAXESS, university job boards)
and record each position as its own programme.

## 4. Save and rank

```
python scripts/grad.py --state <dir> upsert program --json <list.json>
python scripts/grad.py --state <dir> upsert scholarship --json <list.json>
python scripts/grad.py --state <dir> rank
python scripts/grad.py --state <dir> validate
```

`upsert` matches an existing programme by school, programme and track, so re-running research
updates rather than duplicates. Fix everything `validate` lists under `fix`; handle `review` items
or mention them.

## 5. Shortlist with the user

Show each track's top results, one line each: rank, school, programme, deadline, funding, why it
fits. Then excluded ones in one line ("2 closed, 1 unfunded"). Ask which to shortlist (default: the
top 8 per track). Mention any "same school on two tracks" warning from validate.

For each shortlisted programme:

1. `grad.py set P003 --set status=shortlisted`
2. Create its folder (references/drive.md, "Folders for programmes and scholarships").
3. Write a **Brief** Doc into it from references/brief-template.md.
4. For PhDs, a **Faculty Notes** Doc: each matched professor, the overlapping papers, and what the
   applicant could ask or offer. Draft outreach emails only when the user asks.

Then `grad.py checklist` creates checklist items from each programme's requirements.

## 6. Save and report

Upload `programs.json`, render, upload the Dashboard (references/drive.md). Report in a few lines:
how many programmes per track, the top three per track, the nearest deadline, and anything urgent
(a deadline within 14 days, a scholarship that must be applied for before the programme).

## Re-checking

When asked to re-check, or when `validate` reports stale sources: re-open each source for
programmes that aren't finished, update changed facts with a new `checked` date, and list what
changed. Never silently change a deadline: tell the user.
