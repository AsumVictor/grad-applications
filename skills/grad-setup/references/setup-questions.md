# Setup questions and the profile they produce

## Questions

Ask in one round. Offer choices where possible; the user can always type their own answer.

1. **What are you applying for?** Master's, PhD, summer research programmes (paid research
   fellowships and internships for current students), or any mix. For each: the field (e.g.
   Computer Science, Cyber Security, Public Health). Two different fields at the same level are two
   tracks. A summer track also needs the summer it is for (e.g. 2027).
2. **Which intake year?** The year the programme starts (e.g. 2027), not the year they apply.
3. **Which continents, per track?** Africa, Asia, Europe, North America, Oceania, South America.
   Several allowed. Optional: specific countries to focus on or to avoid.
4. **What matters most, per track?** Pick the top two or three:
   funding, research fit, cost, reputation, location, time to deadline.
5. **Budget** if they would self-fund any part: tuition and living cost per year they could cover
   (in USD, or their currency, converted). "None, I need full funding" is a valid answer.
6. **Basics**: name, nationality, current or last institution and degree, whether their degree was
   taught in English (many schools waive English tests then).
7. **Facts eligibility depends on** (take them from the CV when it has them): current study level
   (bachelor, master, phd), when they started it, expected graduation (month and year), whether they
   are enrolled now, and GPA with its scale. These decide eligibility automatically, so get the
   expected graduation exactly right: many summer programmes require you to still be a student the
   year after.
8. **Writing style rules** for essays: anything they never want (e.g. em dashes, American spelling),
   and anything they want (plain sentences, British spelling).

## Mapping priorities to weights

Start from the level's defaults in `grad.py` (DEFAULT_WEIGHTS). For each priority the user picks,
add weight, then let grad.py normalise:

- first choice: set that weight to 0.40
- second choice: 0.25
- third choice: 0.15
- leave the others at their defaults

"I need full funding" also sets `constraints.needs_full_funding: true`, which excludes programmes
known to have no funding (they still appear, marked excluded, so the user sees why).

## Profile JSON passed to `grad.py init`

```json
{
  "name": "Ama Mensah",
  "email": "ama@example.com",
  "nationality": "Ghanaian",
  "current_institution": "Example University, BSc Computer Science",
  "graduation": "2027-05",
  "intake_year": 2027,
  "applicant": {"study_level": "bachelor", "field": "Computer Science", "study_start": "2023-08",
                "expected_graduation": "2027-05", "enrolled": true, "gpa": 3.6, "gpa_scale": 4.0},
  "tracks": [
    {"level": "masters", "field": "Computer Science", "continents": ["Europe", "Asia"],
     "countries": [], "avoid_countries": [], "weights": {"funding": 0.40, "fit": 0.25}},
    {"level": "phd", "field": "Cyber Security", "continents": ["North America", "Europe"],
     "weights": {"fit": 0.40}},
    {"level": "summer", "field": "Computer Science", "year": 2027,
     "continents": ["Europe", "North America", "Asia"]}
  ],
  "budget": {"currency": "USD", "max_tuition_per_year": 5000, "max_living_per_year": 15000},
  "constraints": {"needs_full_funding": false, "english_medium_degree": true,
                  "tests_taken": ["IELTS 7.5 (2026-06)"]},
  "style": {"avoid": ["\u2014"], "notes": "Plain, direct sentences. British spelling."}
}
```

Optional cliche settings under `style`: `cliches_allow` (detector IDs the applicant wants to keep,
e.g. `["claim-passion"]`) and `cliches_extra` (their own banned phrases, e.g.
`[{"phrase": "synergize"}]`). The patterns live in `scripts/cliches.json`.

Track IDs (`T1`, `T2`) and labels ("Masters - Computer Science") are added by `init`.
Valid levels: `masters`, `phd`, `summer`. Valid study levels: `bachelor`, `master`, `phd`. Valid continents: Africa, Asia, Europe, North America, Oceania,
South America.
