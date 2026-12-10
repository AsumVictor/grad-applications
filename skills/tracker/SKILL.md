---
name: tracker
description: "Track my graduate school applications: what's due, checklist items, statuses, recommenders and letters, and the Dashboard in my Google Drive. Use when I ask what's due, update a status (submitted, admitted, rejected), mark something done, add a recommender, or want recommender briefs."
---

# Tracker

Keep the applicant's Dashboard current and tell them what to do next. Read `references/drive.md`
before the first Drive call.

## Load

Read `profile.json`, `programs.json` and `people.json` (and `stories.json` for recommender briefs).
Then read the current Dashboard and apply the user's hand edits to Status and Notes first
(references/drive.md, "The Dashboard and Story Bank sheets").

## "What's due?" / "Where do things stand?"

```
python scripts/grad.py --state <dir> deadlines --within 14
python scripts/grad.py --state <dir> validate
```

Answer in this order, one line each, only the sections that have something:

1. Overdue.
2. Due within 14 days: the date, what, and how many checklist items are still open.
3. Warnings (a recommender not asked yet, a track whose programmes have all closed).
4. Facts to re-check (stale sources from validate). Offer to re-check them with school-research.

Don't list everything later than 14 days unless asked; the Dashboard has it.

## Updating

Find the item first. If the user names a school, match by school and programme; if several match,
ask which in one question. Then:

- Status of a programme: `grad.py set P003 --set status=submitted`
  (researching, shortlisted, applying, submitted, interview, admitted, waitlisted, rejected,
  declined, dropped).
- A checklist item: `grad.py set C0019 --set status=done` (todo, drafting, ready, done, submitted,
  n/a). "Submitted the application" also marks its form, fee and essay items `submitted`.
- An extra item the requirements didn't cover:
  `grad.py upsert check --json '{"program": "P003", "item": "Upload writing sample", "kind": "other", "due": "2026-12-15"}'`.
- After school-research adds programmes or requirements change: `grad.py checklist`.

Say what changed in one line (ID, school, old → new). Then upload the changed JSON, render and
upload the Dashboard.

## Recommenders

Add: `grad.py upsert recommender --json '{"name": "...", "role": "...", "email": "...", "emphasis": "..."}'`.
Assign: `grad.py assign R1 --to P001 P003 SCH01`. Update: `grad.py set R1 --set 'assignments=[...]'`
or ask what changed.

### Recommender brief

When asked (or when a recommender agrees), write one Doc per recommender into **6 Recommenders**
from `references/recommender-brief.md`: programmes and deadlines, how each portal sends the
request, and two to four stories from the story bank that this person saw first-hand, with what
the applicant hopes they will mention. Pick stories where the recommender was present; never ask
a recommender to describe something they didn't see.

If one person writes for both a master's and a PhD track, give each track its own paragraph so the
letters stress the right things.

## Weekly check-in

If the user wants reminders, offer a scheduled task (weekly, using the session's scheduling tools)
that runs this skill's "What's due?" and rebuilds the Dashboard. Mention it once; don't set it up
without a yes.
