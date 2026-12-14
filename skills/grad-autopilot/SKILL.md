---
name: grad-autopilot
description: "Process everything I uploaded to my Graduate Applications folder and prepare my applications: read new CVs, stories, writing samples and documents, then for every shortlisted programme or summer programme build a tailored CV PDF, checklist, brief, essay drafts and recommender briefs, and tell me what only I can do. Use when I say I uploaded files, ask to prepare or update everything, or a scheduled check runs."
---

# Grad autopilot

The user drops files into their Drive folder. You find what's new, update everything that depends
on it, prepare each shortlisted programme as far as Claude can, and end with one readiness report:
what's done, what's drafted for them to review, and what only they can do.

You orchestrate the other grad-applications skills (story-bank, school-research, tracker,
essay-writer). When a step says "follow skill X", load it with the Skill tool and follow its
instructions for that step. If it isn't installed, say which skill is missing and skip that step.

Read `references/drive.md` before the first Drive call and `references/cv-schema.md` before
building `cv.json`.

## 1. Load and scan

1. Find the root folder and read all five state files from `_system` (references/drive.md),
   including `cv.json` (create an empty `{"version": 1}` if it doesn't exist yet).
2. List the files in **1 Raw Stories**, **2 Writing Samples** and **3 Documents** with their
   `modifiedTime`. Write them as JSON (`[{"id", "title", "modifiedTime", "folder"}]`, where
   `folder` is the folder's name) and run:
   `python scripts/grad.py --state <dir> scan --files <files.json>`
3. Nothing new or changed, and nothing shortlisted lacks its materials: skip to step 6.

Don't commit the scan until the end (step 7), so a run that fails halfway is redone next time.

## 2. Documents

For each new or changed file in **3 Documents**, read it and decide what it is: `cv`, `transcript`,
`english-test`, `test-score`, `passport`, `diploma`, `certificate` or `other`. Record it:
`grad.py doc <kind> --file-id <id> --title "<title>"`. Never move, rename or edit these files.

- **CV**: build or update `cv.json` from it by references/cv-schema.md. Only facts in the CV; keep
  existing IDs; tag every entry. If an entry in `cv.json` is missing from the new CV, ask before
  removing it. Take `expected_graduation`, `study_level`, `study_start` and GPA for the profile from
  the CV when the profile lacks them; if they disagree with the profile, ask which is right.
- **CV template** (`cv-template`): turn it into a template spec by references/cv-schema.md ("The
  applicant's own CV template"), confirm it with the user once, and save it with
  `grad.py template --json <spec.json>`. Every tailored CV then follows it exactly.
- **Transcript**: if its GPA differs from the profile's, ask. Don't change grades yourself.
- **Test scores**: note the test, score and date in the document's `--note`.
- **Passports and IDs**: record only that the document exists. Never copy the number anywhere.

## 3. Stories and writing samples

New or changed files in **1 Raw Stories** or **2 Writing Samples**: follow the story-bank skill
(steps 2 to 5). Collect its gap questions for the final report instead of asking them now.

## 4. Eligibility and ranking

If the profile's applicant facts changed (graduation date, GPA, study level), run
`grad.py eligibility` and `grad.py rank`, and note every programme whose eligibility changed
(for example "ETH Zurich fellowship: now not eligible, graduation must be 2028 or later").

## 5. Prepare each shortlisted programme

For each programme and scholarship with status `shortlisted` or `applying`, nearest deadline first.
Skip any whose eligibility is `no` and say so.

1. **Folder and brief.** If it has no folder or Brief, follow the school-research skill's
   shortlisting steps for it.
2. **Checklist.** `grad.py checklist --program <ID>`.
3. **Tailored CV.** Make sure the programme has `cv_focus` (three to six tags from its fit, faculty
   and field, matching the tags in `cv.json`), `cv_format` (`standard`, `academic` or `europass`, as
   the programme asks) and `cv_max_pages` (when it states a limit). Set them with `grad.py set` if
   missing. Then:
   `grad.py cv <ID> --out <dir>/cv`
   It picks and orders the most relevant entries, builds a PDF and Markdown, and cuts the least
   relevant content until it fits the page limit. It never shrinks the type. Upload the PDF to the
   programme's folder (`contentMimeType` `application/pdf`, conversion off) and the Markdown as a
   Doc named `CV (tailored)`. Earlier versions go to `_old`. Set the checklist's CV item to `ready`.
   If `fits` is false, say what's too long. When the user has a CV template, every CV follows it;
   if `grad.py cv` returns a `note` (the programme wants another format), ask the user whether to
   rebuild that one with `--format`. If the programme demands the official Europass editor, say the
   content is ready to paste into it.
4. **Essays.** For each essay item still `todo`: follow the essay-writer skill. To keep a run
   reasonable, draft at most three essays per run, nearest deadlines first, and list the rest
   ("say 'draft the rest' to continue"). Respect each programme's `ai_policy`.
5. **PDF versions.** When a programme wants PDF uploads, or limits length in pages, turn each draft
   into a PDF and check it:
   `grad.py pdf <essay.md> --out <file.pdf> --title "<essay title>" --name "<applicant name>" --max-pages <n>`
   Over the limit: shorten the essay (cut words, never shrink the type) and try again. Upload the
   PDF next to the Doc.
6. **Recommenders.** For each assigned recommender without a brief, follow the tracker skill's
   recommender brief step.

Never submit anything, fill in a portal, pay a fee or email anyone. Those are the user's.

## 6. Readiness report

```
python scripts/grad.py --state <dir> readiness
python scripts/grad.py --state <dir> deadlines --within 21
```

Save the state, render, and upload the Dashboard (references/drive.md). Then report, briefly:

1. What changed this run (files processed, programmes whose eligibility changed).
2. Per programme, nearest deadline first, one block each:
   - **<School - Programme>**, due <date> (<n> days)
   - Ready: tailored CV, <essays drafted> (review them in the folder)
   - Ready to upload: <files from 3 Documents>
   - Only you: <portal form, fee, test score, letters to request or chase>
3. **Only you can do**, one combined list across programmes: letters to request (with who and by
   when), fees, tests, portal steps, answers to gap questions.

## 7. Finish

Commit the scan so these files count as processed:
`grad.py scan --files <files.json> --commit`, then upload `profile.json`.

## Running automatically

Claude can't react to an upload on its own. Two ways to make it automatic:

- The user says "I uploaded my stuff" (or anything like it) after adding files.
- A scheduled task. Offer once, after the first full run: a daily or weekly task that runs this
  skill. With nothing new, it only rebuilds the Dashboard and sends the readiness report when a
  deadline is within 14 days. Set it up only after a yes, with the session's scheduling tools.
