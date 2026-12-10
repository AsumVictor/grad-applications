# Programme and scholarship records

## Programme

```json
{
  "track": "T2",
  "school": "Westfield University",
  "program": "PhD Computer Science (Security)",
  "degree": "phd",
  "country": "United States",
  "city": "Westfield",
  "continent": "North America",
  "url": "https://...",
  "start_term": "Fall 2027",
  "deadline": "2026-12-15",
  "deadline_note": "",
  "app_fee": {"amount": 90, "currency": "USD", "waiver": "available", "waiver_how": "Form on the portal before submitting"},
  "funding": {"type": "full", "detail": "5 years of tuition plus stipend via RA/TA", "covers_tuition": true,
              "stipend": true, "stipend_usd": 40000},
  "cost": {"tuition_per_year_usd": 0, "living_per_year_usd": 30000, "note": "USD at 2026-12-10 rate"},
  "fit": {"score": 5, "why": "One line.",
          "faculty": [{"name": "Prof. ...", "url": "https://...", "overlap": "LLM agent security",
                       "papers": ["https://..."]}]},
  "reputation": 5,
  "location": 3,
  "requirements": {
    "letters": 3,
    "tests": ["GRE optional"],
    "english": "TOEFL 100 or IELTS 7; waived for English-medium degrees",
    "transcript": "unofficial at application",
    "essays": [
      {"id": "E1", "type": "sop", "title": "Statement of purpose", "prompt": "Exact prompt text.", "limit": 1000, "unit": "words"},
      {"id": "E2", "type": "personal-statement", "title": "Personal history", "prompt": "...", "limit": 800, "unit": "words"}
    ],
    "other": ["Writing sample (optional)"]
  },
  "ai_policy": "States that statements must be the applicant's own work.",
  "status": "researching",
  "sources": [{"url": "https://...", "checked": "2026-12-10", "about": "deadline, fee, requirements"}],
  "notes": ""
}
```

Required to save: `track`, `school`, `program`, `continent`, `country`, `url`, at least one
source. Everything else may be missing or `unknown` until found.

- `funding.type`: `full` (tuition and living covered for the normal length), `partial`,
  `none`, `unknown`.
- `app_fee.waiver`: `available`, `none`, `unknown`.
- `essays[].type`: sop, personal-statement, research-proposal, motivation-letter, diversity,
  short-answer, scholarship-essay, cover-letter, other.
- `essays[].unit`: `words`, `characters` or `pages`.
- `status`: researching, shortlisted, applying, submitted, interview, admitted, waitlisted,
  rejected, declined, dropped.
- `grad.py` adds `id`, `folder_name`, `score`, `rank`, `score_breakdown`, `excluded`.

## Scholarship

```json
{
  "name": "Example Foundation Scholars Programme",
  "provider": "Example Foundation",
  "tracks": ["T1"],
  "eligible": "check",
  "eligibility": "Nationals of African countries; master's; financial need",
  "covers": "Tuition, living stipend, travel",
  "deadline": "2027-01-20",
  "apply_how": "Separate application on the foundation site after the university offer",
  "linked_programs": ["P001"],
  "requirements": {"essays": [{"id": "E1", "type": "scholarship-essay", "title": "Leadership essay", "limit": 500, "unit": "words"}], "letters": 2},
  "url": "https://...",
  "status": "researching",
  "sources": [{"url": "https://...", "checked": "2026-12-10", "about": "eligibility, deadline"}]
}
```

A scholarship applied for through the university's own form needs no separate record: put it in
the programme's `funding.detail` instead.
