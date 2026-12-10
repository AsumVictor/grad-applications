---
name: story-bank
description: "Build and update my story bank for grad school applications: read my raw stories in Google Drive, turn each into a structured entry tagged by theme, prompt type and track, and ask me for missing details. Use when I add stories, ask to build or update my story bank, or ask which stories fit a prompt."
---

# Story bank

Turn the applicant's rough stories into a structured bank the essay-writer can pick from. The raw
stories stay exactly as the user wrote them. Everything here comes from them, never from you.

Read `references/drive.md` before the first Drive call, and `references/story-schema.md` before
writing an entry.

## 1. Load

Find the root folder, then read `profile.json` and `stories.json` (references/drive.md).
If there is no root folder, run grad-setup first.

## 2. Find what's new

List the Docs in **1 Raw Stories** (`parentId = '<id>'`, include `modifiedTime`). A file needs
processing when:

- no story has its ID as `raw_file_id` (new story), or
- its `modifiedTime` is later than that story's `updated` (the user edited it).

Also list **2 Writing Samples** and record each one in the profile so the essay-writer can find them:
`grad.py profile --set 'style.samples=[{"file_id": "...", "title": "...", "words": 640}, ...]'`.
If a sample reads like AI-polished text (very even, generic phrasing), ask once whether it was
written without AI help, since the essay-writer copies its voice.

## 3. Structure each story

Read the raw file. One file may hold more than one story; give each its own entry with the same
`raw_file_id`. Write the entry by the schema:

- Use only facts in the raw text. Keep the user's numbers and names exactly.
- Anything an essay would need that the text doesn't say (the result, their own part in a team,
  a number, what they learned) goes into `gaps` as a short question. Never fill a gap yourself.
- `track_relevance` for every track in the profile, using the track's level and field.
- `strength` 1 to 5 by the rubric in the schema.

Add or update with:

```
python scripts/grad.py --state <dir> upsert story --json <file with a list of entries>
```

To update an existing story, include its `id`. IDs (`S01`, `S02`...) are assigned automatically.

## 4. Ask about gaps

After processing, ask about the most useful gaps: at most five questions at once, strongest stories
first, each naming the story ("S02 Capstone red team: what changed after the fix, in numbers?").

When the user answers, don't edit the raw file. Store the answer in the entry's `additions`
(their words, with the date), remove the gap, and raise `strength` if the answer earns it:

```
python scripts/grad.py --state <dir> set S02 --set 'additions=[{"date": "2026-12-10", "text": "..."}]' --set 'gaps=[]'
```

## 5. Save

Upload `stories.json` (and `profile.json` if samples changed), render, and upload the new Story
Bank sheet (references/drive.md).

## 6. Report

Two or three lines: how many stories were added or updated, which themes are thin or missing for
each track (e.g. "no setback story yet for the PhD track"), and the gap questions if any.

## "Which stories fit this prompt?"

```
python scripts/grad.py --state <dir> stories --track T2 --prompt-type sop --limit 6
```

Then read the top candidates' entries and answer with two or three picks and why each fits the
prompt, in one line each.
