# Story entry

```json
{
  "id": "S02",
  "title": "Breaking our own agent framework",
  "raw_file_id": "<Drive ID of the raw Doc>",
  "raw_title": "S02 Capstone red team",
  "summary": "Two sentences, plain, from the raw text.",
  "context": "Where and when, in a few words.",
  "role": "What the user personally did, not the team.",
  "actions": "The concrete steps they took.",
  "outcome": "The result, with the user's numbers. Empty if the raw text doesn't say.",
  "evidence": ["30 injection tests", "paper submitted to X"],
  "reflection": "What they learned or changed, only if they said it.",
  "themes": ["research", "security", "setback"],
  "prompt_types": ["sop", "research-proposal"],
  "track_relevance": {"T1": "medium", "T2": "high"},
  "strength": 4,
  "gaps": ["What changed after the fix, in numbers?"],
  "additions": [{"date": "2026-12-10", "text": "The user's answer to a gap question."}],
  "used_in": [],
  "updated": "2026-12-10"
}
```

## Themes (use these words so stories can be searched)

research, technical-depth, leadership, teamwork, initiative, entrepreneurship, community-impact,
education, setback, failure-and-recovery, ethics, interdisciplinary, persistence, adaptability,
mentorship, communication, global-perspective, career-goal, motivation-origin

Add a new theme only when none of these fits.

## Prompt types

`sop` (statement of purpose: research and academic goals), `personal-statement` (who they are,
background, journey), `research-proposal`, `motivation-letter` (European style: why this
programme), `diversity`, `short-answer`, `scholarship-essay` (leadership, impact, giving back),
`cover-letter` (PhD positions advertised as jobs), `other`.

## Track relevance

For each track: `high` (directly shows ability in that field or level), `medium` (transferable),
`low` (background only), `none` (don't use). A PhD track values research, independence and
technical depth; a master's track also values projects, impact and career direction.

## Strength rubric (1 to 5)

- **5**: specific situation, the user's own actions, a clear result with a number or proof, and a
  reflection. Could anchor an essay.
- **4**: specific with a result, missing one of number or reflection.
- **3**: clear story, vague result or unclear personal role.
- **2**: an activity more than a story (what, not what happened).
- **1**: a line or a list of facts.

## Never

- Add facts, numbers, names or feelings that aren't in the raw text or the user's additions.
- Make a team result sound individual. If the role is unclear, that is a gap.
- Store sensitive details the user marked private; leave them out of the entry and note
  "private details omitted" in `context`.
