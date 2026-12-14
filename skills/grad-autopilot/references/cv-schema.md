# cv.json: the structured master CV

Built from the CV the user uploads to **3 Documents**. `grad.py cv` tailors it per programme. It
only selects, orders and trims entries; it never rewrites them. So write each bullet the way it
should appear on a CV, from the user's own wording.

```json
{
  "version": 1,
  "contact": {"name": "", "email": "", "phone": "", "location": "City, Country",
              "links": ["github.com/...", "linkedin.com/in/..."]},
  "education": [
    {"school": "", "degree": "BSc", "field": "Computer Science", "location": "",
     "start": "2023-08", "end": "2027-12 (expected)", "gpa": "3.85/4.00",
     "details": ["Dean's List every semester", "Exchange semester at ..."]}
  ],
  "experience": [
    {"id": "X1", "kind": "research", "title": "Research Assistant", "org": "", "location": "",
     "start": "2026-10", "end": "present", "tags": ["research", "ml", "health"],
     "bullets": ["Designed ...", "Built ..."], "priority": 0}
  ],
  "projects": [
    {"id": "J1", "title": "", "start": "2025", "end": "2025", "tags": ["ml", "security"],
     "bullets": ["CNN on 12K videos, 93% accuracy"]}
  ],
  "awards": [{"title": "", "year": 2025, "detail": "", "tags": ["ml"]}],
  "publications": [{"citation": "Authors. Title. Venue, year.", "year": 2026, "status": "under review"}],
  "skills": {"Programming": ["Python", "C"], "Machine learning": ["PyTorch"]},
  "languages": [{"language": "English", "level": "Fluent"}]
}
```

## Rules

- **Facts only, from the uploaded CV** (and the story bank where it adds detail the user wrote).
  Numbers exactly as given. Nothing invented, no inflated titles.
- **`kind`**: `research`, `work`, `teaching`, `leadership` or `volunteer`. Research CVs (PhD and
  summer research tracks) put `research` entries first, so classify carefully: research means
  investigating a question (a lab, a research assistantship, a research competition team), not
  building a product.
- **`tags`**: lower case, from this list where possible so they match programmes' `cv_focus`:
  research, ml, ai, nlp, vision, security, systems, os, networks, hci, data, theory, algorithms,
  robotics, health, biology, finance, education, mobile, web, backend, software, embedded, quantum,
  leadership, teaching, community, entrepreneurship.
- **`bullets`**: strongest first. The tailoring keeps the first one or two on a one-page CV.
- **`priority`**: optional boost (1 to 3) for entries the user says must always appear.
- **IDs**: keep existing IDs when updating, so programme choices and history stay stable.
- **Dates**: `YYYY-MM` or `YYYY`; `present` for ongoing; mark expected dates "(expected)".
- Leave out anything private: ID numbers, date of birth, marital status, photos. Add them only if
  a programme's format requires them, and only when the user provides them for that programme.

## The applicant's own CV template

When the user gives a CV template (a file of kind `cv-template` in **3 Documents**, or one they
attach), every tailored CV must follow it **strictly**: the same section headings with the same
wording and capitals, in the same order, the same entry layout, date style, header and font.
Tailoring only decides which entries fill each section and trims to the page limit.

Read the template and write its structure as a spec, then save it with
`grad.py template --json <spec.json>` (it validates the spec):

```json
{
  "header": "{name}\n{email} | {phone} | {links}",
  "sections": [
    {"heading": "EDUCATION", "source": "education"},
    {"heading": "RESEARCH EXPERIENCE", "source": "experience", "kinds": ["research"]},
    {"heading": "PROFESSIONAL EXPERIENCE", "source": "experience", "kinds": ["work"]},
    {"heading": "SELECTED PROJECTS", "source": "projects"},
    {"heading": "LEADERSHIP AND SERVICE", "source": "experience", "kinds": ["leadership", "teaching", "volunteer"]},
    {"heading": "HONOURS AND AWARDS", "source": "awards"},
    {"heading": "TECHNICAL SKILLS", "source": "skills"}
  ],
  "entry": "**{title}** | {org}, {location}",
  "education_entry": "{school} | {degree} in {field}",
  "date_format": "Mon YYYY",
  "date_separator": " - ",
  "dates": "right",
  "font": "Times",
  "font_size": 11,
  "max_pages": 1
}
```

- `sections`: copy every heading exactly as written in the template, in its order. `source` is one
  of education, experience, projects, awards, publications, skills, languages. Split experience
  into several sections with `kinds` when the template does.
- `entry` / `education_entry`: the first line of an entry, with fields `{title}`, `{org}`,
  `{location}`, `{dates}`, `{school}`, `{degree}`, `{field}`, `{gpa}`. Wrap a field in `**` for
  bold when the template bolds it.
- `date_format`: `Mon YYYY`, `MM/YYYY`, `YYYY-MM` or `YYYY`. `dates`: `right` (aligned right) or
  `inline` (use `{dates}` in the pattern).
- `font`: the closest of Helvetica (sans-serif), Times (serif) or Courier; `font_size` at least 10.
- Show the user the spec as a short list (headings in order, entry line example, date example,
  font) and ask them to confirm it once before building CVs with it. Strict means their call.

If a programme requires its own format (for example the official Europass CV), the template still
wins by default and `grad.py cv` returns a `note`. Ask the user whether to rebuild that programme's
CV in the required format (`--format europass`).

Exact visual details beyond structure (colours, logos, two-column layouts) aren't reproduced in
the PDF. If the user needs a pixel-identical document, give them the tailored Markdown to paste
into their own template file.
