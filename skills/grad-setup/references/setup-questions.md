# Setup questions and the profile they produce

## Questions

Ask in one round. Offer choices where possible; the user can always type their own answer.

1. **What are you applying for?** Master's, PhD, or both. For each: the field (e.g. Computer
   Science, Cyber Security, Public Health). Two different fields at the same level are two tracks.
2. **Which intake year?** The year the programme starts (e.g. 2027), not the year they apply.
3. **Which continents, per track?** Africa, Asia, Europe, North America, Oceania, South America.
   Several allowed. Optional: specific countries to focus on or to avoid.
4. **What matters most, per track?** Pick the top two or three:
   funding, research fit, cost, reputation, location, time to deadline.
5. **Budget** if they would self-fund any part: tuition and living cost per year they could cover
   (in USD, or their currency, converted). "None, I need full funding" is a valid answer.
6. **Basics**: name, nationality, current or last institution and degree, graduation date, whether
   their degree was taught in English (many schools waive English tests then).
7. **Writing style rules** for essays: anything they never want (e.g. em dashes, American spelling),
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
  "tracks": [
    {"level": "masters", "field": "Computer Science", "continents": ["Europe", "Asia"],
     "countries": [], "avoid_countries": [], "weights": {"funding": 0.40, "fit": 0.25}},
    {"level": "phd", "field": "Cyber Security", "continents": ["North America", "Europe"],
     "weights": {"fit": 0.40}}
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
Valid levels: `masters`, `phd`. Valid continents: Africa, Asia, Europe, North America, Oceania,
South America.
