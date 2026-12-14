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
  "eligibility": [
    {"criterion": "Enrolled in a bachelor's or master's in CS or a related field",
     "rule": {"type": "study_level_in", "levels": ["bachelor", "master"]}},
    {"criterion": "Expected graduation in the year after the programme or later",
     "rule": {"type": "graduation_not_before", "date": "2028-01-01"}},
    {"criterion": "Two years of study completed by the start",
     "rule": {"type": "min_years_completed", "years": 2, "by": "2027-07-02", "masters_meet": true}},
    {"criterion": "Good working knowledge of English (may be assessed at interview)",
     "rule": {"type": "manual", "status": "met", "note": "English-medium degree"}}
  ],
  "rules": ["Do not contact faculty directly"],
  "cv_focus": ["security", "ml", "research"],
  "cv_format": "standard",
  "cv_max_pages": 2,
  "upload_rules": ["PDF only", "No password-protected files"],
  "status": "researching",
  "sources": [{"url": "https://...", "checked": "2026-12-10", "about": "deadline, fee, requirements"}],
  "notes": ""
}
```

`cv_focus`: three to six tags (see the autopilot's cv-schema tag list) describing what this
programme cares about; the tailored CV leads with entries that match. `cv_format`: `standard`,
`academic` or `europass` when the programme asks for one. `cv_max_pages`: its page limit, if any.

`eligibility` rule types: `study_level_in` (levels), `graduation_not_before` (date),
`graduation_by` (date), `min_years_completed` (years, by, masters_meet), `nationality_in` /
`nationality_not_in` (countries), `min_gpa` (value, scale), `enrolled`, `manual` (status: met,
not_met or unknown; note). `grad.py` adds `eligible`: overall `yes`, `no` or `check`, with reasons.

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
