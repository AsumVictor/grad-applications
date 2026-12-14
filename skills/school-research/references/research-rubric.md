# How to score what grad.py can't measure

`grad.py rank` combines six components with the track's weights. Three of them come from facts
(funding, cost, deadline). Three are your judgement, scored 0 to 5 by this rubric so runs stay
consistent. Write one line of reason for each.

## Fit (`fit.score`)

Judged against the applicant's story bank, CV and stated interests.

- **5**: Several faculty (PhD) or a named specialisation (master's) match the applicant's main
  interest directly, and the applicant has done related work.
- **4**: Clear match in the area, with one strong faculty match or a fitting specialisation.
- **3**: Related area; the applicant could grow into it.
- **2**: General programme in the field with no specific match.
- **1**: Weak match; only included because of funding or location.

For PhDs, no faculty with recent overlapping papers means 2 or lower.

## Reputation (`reputation`)

How strong the programme is in this field, not the university overall. Use subject rankings (for
example CSRankings for CS research, QS or THE by subject) as signals, and say which one.

- **5**: Among the top programmes in the field worldwide.
- **4**: Very strong nationally, well known internationally.
- **3**: Solid, recognised.
- **2**: Smaller or newer programme.
- **1**: Little evidence either way.

## Location (`location`)

Against the profile: the countries they named, countries to avoid, and, when known,
post-study work options and cost of living. 5 = a country they asked for with good post-study work
routes; 3 = neutral; 1 = a country they said to avoid (or exclude it instead).

## Funding as grad.py treats it

| funding.type | value |
|---|---|
| full | 1.0 |
| partial | 0.6 |
| none | 0.1 |
| unknown | regional prior below |

A linked scholarship the applicant is eligible for adds 0.3 (0.15 if eligibility is "check").

Priors for unknown funding, because norms differ by region:

- PhD, North America: 0.75. Research PhDs usually fund admitted students through assistantships.
- PhD, Europe: 0.55. Often salaried positions, but per project; many programmes have no general
  funding.
- PhD, Oceania: 0.45. PhD, Asia: 0.40. Government scholarships matter most there.
- Master's anywhere: 0.25. Master's degrees are usually self-funded or scholarship-funded.
- Summer research programmes: 0.40. Many pay a stipend and travel, many don't.

Summer tracks weight fit (0.35), then reputation of the host lab or institute (0.20) and funding
(0.20). Their "reputation" means the host's research strength in the field.

## Eligibility

Not a weighted component: a programme the applicant isn't eligible for is excluded, whatever its
score. `check` programmes are ranked but flagged until the missing fact is known.

Confirm funding instead of relying on a prior whenever possible: it is the component that moves
rankings most.

## Deadline component

Closed (deadline passed and not yet applied): excluded. Under 7 days: 0.2. Under 21 days: 0.6.
Otherwise 1.0. Unknown: 0.5.
