---
name: grad-setup
description: "Set up my graduate school applications: ask my targets (master's, PhD and/or summer research programmes, fields, continents, intake year), create the Graduate Applications folder in my Google Drive with its Dashboard and Story Bank. Use when I want to start grad school applications or change my targets."
---

# Grad setup

Create the applicant's workspace in Google Drive and record what they are applying for. Every other
grad-applications skill (story-bank, school-research, tracker, essay-writer) depends on what this
one creates.

Read `references/drive.md` before the first Drive call. Its rules apply to every step here.

## 1. Check Drive

Use tool search for "Google Drive". If there are no Drive tools, say the user needs to connect
Google Drive in Claude's connector settings and stop.

## 2. Ask the setup questions

Read `references/setup-questions.md` and ask its questions. Rules:

- Ask everything in one round (AskUserQuestion when available, otherwise a short numbered list).
  Follow-ups only for answers that don't map onto the profile.
- If the user already has a CV in a "3 Documents" folder or attached one, read it first and fill
  name, institution and graduation from it. Don't ask what the CV says.
- One **track** per level-and-field pair. "Master's in CS and PhD in cyber security" is two tracks.
  Summer research programmes are a track too (level `summer`), with the summer's year.
- Get the applicant facts that eligibility depends on (study level, start, expected graduation,
  enrollment, GPA). Read them from the CV when possible and confirm the expected graduation month.
  Each track has its own continents (and optional countries) and its own priorities.
- If the intake year's main deadlines have probably passed for a chosen continent (for example US
  PhDs in mid-December for the next autumn), say so in one line now, and keep going.

## 3. Find or create the root folder

The root is named `Graduate Applications <intake year>`.

- Search for it (see references/drive.md). If it exists, ask whether to use it. Never create a
  second folder with the same name.
- If the user gave a folder link, use that folder, and suggest renaming it to the standard name
  only if it has a different name.
- If it doesn't exist, create it in My Drive.

## 4. Create the layout

Write the answers as JSON (shape in references/setup-questions.md) to
`~/grad-work/<year>/setup-answers.json`, then:

```
python scripts/grad.py --state ~/grad-work/<year>/_system init --profile ~/grad-work/<year>/setup-answers.json
```

It validates the answers, writes the four state files and prints `layout`: the folders and files to
create. For each folder in `layout.folders`, search the root first and create it only if missing
(`_system/_old` goes inside `_system`). Never move or rename anything that is already there.

If the folder already holds files at the top level that belong in a subfolder (stories, a CV, a
transcript), list where you would put each one and move them only after the user says yes.

Record the IDs, then upload the state and render the sheets:

```
python scripts/grad.py --state <dir> profile --set drive.root_folder_id=<id> --set drive.system_folder_id=<id> --set 'drive.folders={"1 Raw Stories": "<id>", ...}'
python scripts/grad.py --state <dir> render --out ~/grad-work/<year>/render
```

Upload the four JSON files to `_system` and the two sheets to the root, as references/drive.md
describes.

## 5. Re-running setup

When the profile already exists, setup changes it instead of starting over:

- New or changed targets: `grad.py profile --set ...` or `--add-track '<json>'`. Create the new
  track's `4 <Level> - <Field>` folder. Never rename or move an existing track folder that has
  programmes in it; ask first.
- Missing folders are recreated; existing ones are left alone.

## 6. Hand over

One short message:

- the folder is ready (name it);
- next: put one Google Doc per story in **1 Raw Stories** (rough notes are fine), and some of their
  own unedited writing in **2 Writing Samples** (old essays, emails, blog posts written without AI);
  CV and transcript in **3 Documents**;
- then ask Claude to "build my story bank", and to "find programmes" when ready.

Don't list every folder; they can open it.

## Applying again next year

If the user is starting a new intake year and an older `Graduate Applications <year>` exists, offer
to copy its raw stories, writing samples, Documents and `stories.json` into the new folder (copies,
not moves). Programmes, scholarships and the Dashboard start fresh.
