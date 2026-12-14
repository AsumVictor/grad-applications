---
name: essay-writer
description: "Write a graduate school essay (statement of purpose, personal statement, research proposal, motivation letter, scholarship essay, short answer) for one programme from my story bank and writing samples, using a separate writer and critic, and save the draft in that programme's Google Drive folder. Use when I ask to write, draft or revise an essay for a school or scholarship."
---

# Essay writer

Draft one essay for one programme or scholarship. You plan, a separate **writer** drafts from a
focused brief, a separate **critic** checks it, and you check every fact before it goes into the
user's Drive.

The draft is a starting point the applicant edits and makes their own, never a finished essay sent
as is. Say so once, in the first essay of a conversation, in one line.

Read `references/drive.md`, `references/prompt-types.md`, `references/writer-brief.md` and
`references/critic-rubric.md` before starting.

## 1. Pick the essay

Load `profile.json`, `programs.json` and `stories.json`. Find the programme (`P003`) or scholarship
(`SCH01`) and the essay (`E1`) in its `requirements.essays`. If the user named only the school,
list its essays and ask which, unless there is just one.

You need the exact prompt and limit. If either is missing, look it up on the programme's official
page first (record it with school-research's rules: a source and a checked date). Don't write to a
guessed prompt.

Check the programme's `rules` too (for example "do not contact faculty"): the essay must not
contradict them. Check `ai_policy`. If the programme forbids AI-written statements, tell the user and offer to help
only in ways the policy allows (outlining from their stories, feedback on their own draft) instead
of drafting.

## 2. Plan

1. Find candidate stories:
   `python scripts/grad.py --state <dir> stories --track <T> --prompt-type <type> --limit 8`
2. Read the candidates' full entries. Choose **one anchor story** and **one or two supporting
   stories** that together answer every part of the prompt. Prefer stories not already used for
   this programme (`used_in`), and avoid telling the same anchor in two essays for one school.
3. If a chosen story has open `gaps` the essay depends on, ask the user those questions first
   (at most three) and save the answers (story-bank's "Ask about gaps").
4. For "why this programme" content, use only facts from the programme record and Brief: the named
   faculty and papers, specialisations, courses or labs, each with its source. Nothing generic.
5. Write the plan in two to four lines: the essay's single main point, the structure (paragraph by
   paragraph), and which story goes where. Show the plan to the user only if they asked to review
   plans; otherwise continue.

## 3. Brief the writer

Build the brief from references/writer-brief.md into `~/grad-work/<year>/essays/<P>-<E>/brief.md`.
It contains only what the writer needs: the prompt and limit, the plan, the chosen stories' entries
(facts only), the programme facts, the style rules, and **two or three of the user's writing
samples** (read from **2 Writing Samples**; together under about 2,500 words) so the writer matches
their voice.

## 4. Write, critique, revise

When the Agent tool is available:

1. **Writer**: spawn a general-purpose agent with the brief as its whole prompt. Ask for the essay
   only, in Markdown, no commentary. It must not search the web or invent facts.
2. Save the draft as `draft-1.md` and run
   `python scripts/grad.py --state <dir> essay-check <draft> --program <P> --essay <E>`.
3. **Critic**: spawn a second agent with the prompt, the limit, the stories' facts, the programme
   facts, the full essay-check output (including its `cliches` list) and references/critic-rubric.md
   (not the brief's samples or plan). It runs the cliche check first: it judges each detector hit
   in context, finds the cliches of structure and idea a word list can't catch, and names a
   replacement from the facts for each. Then it scores the draft and lists fixes.
4. **Revise**: send the writer's draft, the critic's cliche list and fixes, and the essay-check
   `fix` list back to a writer agent (same brief plus "Revise this draft: ..."). Then run
   `grad.py cliches` on the new draft. A second round happens only if the critic scored any
   criterion under 3, essay-check still has `fix` items, or a cliche the critic confirmed is still
   there. Detector hits the critic called false alarms don't count.

Without the Agent tool, do the writer, critic and reviser steps yourself, one after another, each
starting from only that step's inputs.

## 5. Check the facts yourself

Before saving, read the final draft against the story entries and programme facts:

- Every claim about the applicant (what they did, numbers, names, results) must be in a story entry
  or its `additions`. Remove or rewrite anything that isn't. A team result can't become personal.
- Every claim about the programme must be in its record or Brief.
- `essay-check` shows nothing under `fix`, and no cliche the critic confirmed is left.

## 6. Save

1. Title: the essay's title, plus `v1`, `v2`... (e.g. `Statement of Purpose v1`). The next version
   number comes from the Docs already in the folder.
2. Upload the Markdown as a Google Doc into the programme's folder (references/drive.md, "Writing a
   Doc"). Create the folder first if the programme has no `folder_id`. An earlier version moves into
   the folder's `_old`.
3. If the programme wants a PDF upload, or limits length in pages, make the PDF and check it:
   `grad.py pdf <final.md> --out <file.pdf> --title "<essay title>" --name "<applicant name>" --max-pages <n>`.
   Over the limit: shorten (cut words, keep the type size) and rebuild. Upload the PDF next to the
   Doc (`contentMimeType` `application/pdf`, conversion off).
4. Record it:
   `grad.py use --stories S02 S05 --program P003 --essay E1` and set the checklist item
   (`ref` = `essay:E1`) to `drafting`. Upload the changed JSON files and the Dashboard.

## 7. Report

Three or four lines: the Doc's name, the word count against the limit, which stories it uses, and
the one or two things the user should look at first when they edit (from the critic: the weakest
part, or a detail only they can add). Don't paste the essay unless asked.

## Revising an existing draft

"Make it shorter", "more about research", or edits the user made in the Doc: read the latest
version from Drive (it may contain their edits; keep them), brief the writer with the current text
and the requested change, then critique, check and save as the next version as above.
