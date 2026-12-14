#!/usr/bin/env python3
"""grad.py: the shared command-line tool behind every grad-applications skill.

The skills keep the applicant's data as four small JSON files (the "state"):

    profile.json   who they are, their tracks (level + field + continents), weights, Drive IDs
    stories.json   the structured story bank built from their raw stories
    programs.json  programmes, scholarships and the checklist
    people.json    recommenders and what each one writes for

In Google Drive these live in the "_system" folder. A skill reads them from Drive,
writes them to a local working folder, runs this tool on that folder, then uploads
the changed files and the rendered Dashboard and Story Bank spreadsheets.

Every command prints one JSON object. Exit code 0 means success, 1 means the command
ran but found problems you must fix, 2 means bad input.

This file is copied into each skill's scripts/ folder by tools/sync_shared.py.
Edit it only in shared/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path

VERSION = 1
TODAY = dt.date.today()

LEVELS = {"masters": "Masters", "phd": "PhD", "summer": "Summer Research"}
STUDY_LEVELS = ["bachelor", "master", "phd"]
CONTINENTS = ["Africa", "Asia", "Europe", "North America", "Oceania", "South America"]
PROGRAM_STATUSES = ["researching", "shortlisted", "applying", "submitted", "interview",
                    "admitted", "waitlisted", "rejected", "declined", "dropped"]
CHECK_STATUSES = ["todo", "drafting", "ready", "done", "submitted", "n/a"]
CHECK_KINDS = ["essay", "letter", "test", "transcript", "cv", "fee", "form", "proposal", "portfolio", "other"]
REC_STATUSES = ["to-ask", "asked", "agreed", "submitted", "declined"]
FUNDING_TYPES = ["full", "partial", "none", "unknown"]
ESSAY_TYPES = ["sop", "personal-statement", "research-proposal", "motivation-letter",
               "diversity", "short-answer", "scholarship-essay", "cover-letter", "other"]
RELEVANCE = {"high": 1.0, "medium": 0.6, "low": 0.2, "none": 0.0}

# Default ranking weights per level. A master's applicant usually cares most about money;
# a PhD applicant about research fit, because many PhDs come funded.
DEFAULT_WEIGHTS = {
    "masters": {"funding": 0.30, "fit": 0.25, "cost": 0.15, "reputation": 0.10, "location": 0.10, "deadline": 0.10},
    "phd": {"fit": 0.40, "funding": 0.20, "reputation": 0.15, "location": 0.10, "deadline": 0.10, "cost": 0.05},
    # Summer research programmes and research internships: the lab and the name matter most,
    # then whether the stipend and travel are covered.
    "summer": {"fit": 0.35, "reputation": 0.20, "funding": 0.20, "location": 0.10, "deadline": 0.10, "cost": 0.05},
}

# What "unknown" funding most likely means, by level and continent. Research still has to
# confirm it; this only keeps an unconfirmed programme from being ranked as if unfunded.
UNKNOWN_FUNDING_PRIOR = {
    ("phd", "North America"): 0.75,   # US/Canada research PhDs usually fund admitted students
    ("phd", "Europe"): 0.55,          # often salaried positions, but per project
    ("phd", "Oceania"): 0.45,
    ("phd", "Asia"): 0.40,
}
DEFAULT_UNKNOWN_FUNDING = 0.25
SUMMER_UNKNOWN_FUNDING = 0.40  # many summer research programmes pay a stipend; many do not

STALE_DAYS = 45  # facts older than this get flagged for re-checking

STATE_FILES = {
    "profile": "profile.json",
    "stories": "stories.json",
    "programs": "programs.json",
    "people": "people.json",
    "cv": "cv.json",
}

CLICHE_FILE = Path(__file__).with_name("cliches.json")
PLACEHOLDER = re.compile(r"\[[^\]]{0,40}\]|\bTODO\b|\bTBD\b|\bXX+\b|<[^>]{0,40}>|\{[^}]{0,40}\}")


# ---------------------------------------------------------------- output helpers

def out(result: dict, code: int = 0) -> None:
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    sys.exit(code)


def fail(message: str, code: int = 2, **extra) -> None:
    out({"ok": False, "error": message, **extra}, code)


# ---------------------------------------------------------------- state IO

def blank_state() -> dict:
    return {
        "profile": {"version": VERSION, "tracks": [], "drive": {}, "style": {"avoid": []}},
        "stories": {"version": VERSION, "stories": []},
        "programs": {"version": VERSION, "programs": [], "scholarships": [], "checklist": []},
        "people": {"version": VERSION, "recommenders": []},
        "cv": {"version": VERSION},
    }


def load_state(folder: Path) -> dict:
    state = blank_state()
    for key, name in STATE_FILES.items():
        path = folder / name
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                fail(f"{name} is not valid JSON: {e}", file=str(path))
            state[key].update(data)
    return state


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def save_state(folder: Path, state: dict, keys: list[str]) -> list[str]:
    written = []
    for key in keys:
        write_json(folder / STATE_FILES[key], state[key])
        written.append(STATE_FILES[key])
    return written


def read_json_arg(value: str):
    """A JSON argument: inline JSON, '-' for stdin, or a path to a .json file."""
    if value == "-":
        text = sys.stdin.read()
    elif value.strip().startswith(("{", "[")):
        text = value
    else:
        p = Path(value)
        if not p.exists():
            fail(f"no such file: {value}")
        text = p.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        fail(f"input is not valid JSON: {e}")


# ---------------------------------------------------------------- small utilities

def parse_date(s) -> dt.date | None:
    if not s:
        return None
    if isinstance(s, dt.date):
        return s
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def days_until(s) -> int | None:
    d = parse_date(s)
    return None if d is None else (d - TODAY).days


def next_id(items: list[dict], prefix: str, width: int) -> str:
    n = 0
    for it in items:
        m = re.fullmatch(rf"{prefix}(\d+)", str(it.get("id", "")))
        if m:
            n = max(n, int(m.group(1)))
    return f"{prefix}{n + 1:0{width}d}"


def find(items: list[dict], item_id: str) -> dict | None:
    return next((it for it in items if it.get("id") == item_id), None)


def deep_merge(base: dict, new: dict) -> dict:
    for k, v in new.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_merge(base[k], v)
        else:
            base[k] = v
    return base


def set_dotted(obj: dict, dotted: str, raw: str) -> None:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    keys = dotted.split(".")
    cur = obj
    for k in keys[:-1]:
        if not isinstance(cur.get(k), dict):
            cur[k] = {}
        cur = cur[k]
    cur[keys[-1]] = value


def parse_sets(pairs: list[str]) -> list[tuple[str, str]]:
    res = []
    for p in pairs or []:
        if "=" not in p:
            fail(f"--set needs key=value, got: {p}")
        k, v = p.split("=", 1)
        res.append((k.strip(), v))
    return res


def track_by_id(profile: dict, tid: str) -> dict | None:
    return find(profile.get("tracks", []), tid)


def track_label(track: dict) -> str:
    return track.get("label") or f"{LEVELS.get(track.get('level'), track.get('level', '?'))} - {track.get('field', '?')}"


def safe_name(s: str) -> str:
    """Drive titles: keep letters, digits, spaces and . _ -; drop the rest."""
    s = re.sub(r"[&]", " and ", s)
    s = re.sub(r"[^\w .\-]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def program_folder_name(p: dict) -> str:
    return safe_name(f"{p.get('school', '?')} - {p.get('program', '?')}")


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- validation

def validate_state(state: dict) -> dict:
    fix, review = [], []
    prof = state["profile"]
    tracks = prof.get("tracks", [])
    tids = {t.get("id") for t in tracks}
    if not prof.get("intake_year"):
        fix.append("profile: intake_year is missing")
    if not tracks:
        fix.append("profile: no tracks (each needs level, field, continents)")
    for t in tracks:
        tag = f"track {t.get('id')}"
        if t.get("level") not in LEVELS:
            fix.append(f"{tag}: level must be one of {list(LEVELS)}")
        if not t.get("field"):
            fix.append(f"{tag}: field is missing")
        bad = [c for c in t.get("continents", []) if c not in CONTINENTS]
        if not t.get("continents"):
            fix.append(f"{tag}: choose at least one continent")
        if bad:
            fix.append(f"{tag}: unknown continents {bad}; use {CONTINENTS}")
        w = t.get("weights") or {}
        if w and any(not isinstance(v, (int, float)) or v < 0 for v in w.values()):
            fix.append(f"{tag}: weights must be non-negative numbers")

    pr = state["programs"]
    pids = set()
    seen_school_track = {}
    for p in pr.get("programs", []):
        tag = f"program {p.get('id')} ({p.get('school')} - {p.get('program')})"
        if p.get("id") in pids:
            fix.append(f"{tag}: duplicate id")
        pids.add(p.get("id"))
        if p.get("track") not in tids:
            fix.append(f"{tag}: track {p.get('track')} is not in the profile")
        if p.get("status", "researching") not in PROGRAM_STATUSES:
            fix.append(f"{tag}: status must be one of {PROGRAM_STATUSES}")
        if (p.get("funding") or {}).get("type", "unknown") not in FUNDING_TYPES:
            fix.append(f"{tag}: funding.type must be one of {FUNDING_TYPES}")
        if p.get("deadline") and not parse_date(p["deadline"]):
            fix.append(f"{tag}: deadline must be YYYY-MM-DD")
        if p.get("continent") and p["continent"] not in CONTINENTS:
            fix.append(f"{tag}: continent must be one of {CONTINENTS}")
        if not p.get("sources"):
            review.append(f"{tag}: no sources; every fact needs a link and a checked date")
        for s in p.get("sources", []):
            age = days_until(s.get("checked"))
            if age is None:
                review.append(f"{tag}: source {s.get('url')} has no checked date")
            elif -age > STALE_DAYS and p.get("status") not in ("submitted", "admitted", "rejected", "declined", "dropped"):
                review.append(f"{tag}: source checked {-age} days ago; re-check it")
        if not p.get("deadline") and p.get("status") in ("shortlisted", "applying"):
            review.append(f"{tag}: shortlisted but no deadline")
        for e in (p.get("requirements") or {}).get("essays", []):
            if e.get("type", "other") not in ESSAY_TYPES:
                fix.append(f"{tag}: essay {e.get('id')} type must be one of {ESSAY_TYPES}")
        seen_school_track.setdefault(p.get("school", "").strip().lower(), set()).add(p.get("track"))
    for school, ts in seen_school_track.items():
        if school and len(ts) > 1:
            review.append(f"'{school}' appears on more than one track; check whether it allows two applications in one cycle, and keep the stories consistent")

    for p in pr.get("programs", []):
        tag = f"program {p.get('id')} ({p.get('school')} - {p.get('program')})"
        for c in p.get("eligibility", []) or []:
            rt = (c.get("rule") or {}).get("type", "manual")
            if rt not in ELIGIBILITY_RULES:
                fix.append(f"{tag}: eligibility rule type '{rt}' unknown; use one of {list(ELIGIBILITY_RULES)}")
        if p.get("status") in ("researching", "shortlisted", "applying") and p.get("track") in tids:
            e = evaluate_eligibility(p, prof)
            if e["overall"] == "check":
                review.append(f"{tag}: eligibility unclear: {e['summary']}")
            elif e["overall"] == "no" and p.get("status") != "researching":
                review.append(f"{tag}: marked {p.get('status')} but not eligible: {e['summary']}")
    app = prof.get("applicant") or {}
    if app.get("study_level") and app["study_level"] not in STUDY_LEVELS:
        fix.append(f"profile: applicant.study_level must be one of {STUDY_LEVELS}")
    for k in ("expected_graduation", "study_start"):
        if app.get(k) and not parse_month(app[k]):
            fix.append(f"profile: applicant.{k} must be YYYY, YYYY-MM or YYYY-MM-DD")

    sids = set()
    for s in pr.get("scholarships", []):
        sids.add(s.get("id"))
        tag = f"scholarship {s.get('id')} ({s.get('name')})"
        if s.get("deadline") and not parse_date(s["deadline"]):
            fix.append(f"{tag}: deadline must be YYYY-MM-DD")
        for t in s.get("tracks", []):
            if t not in tids:
                fix.append(f"{tag}: track {t} is not in the profile")
        if not s.get("sources"):
            review.append(f"{tag}: no sources")
    for c in pr.get("checklist", []):
        tag = f"checklist {c.get('id')}"
        owner = c.get("program") or c.get("scholarship")
        if owner not in pids and owner not in sids:
            fix.append(f"{tag}: belongs to unknown {owner}")
        if c.get("status", "todo") not in CHECK_STATUSES:
            fix.append(f"{tag}: status must be one of {CHECK_STATUSES}")
        if c.get("kind", "other") not in CHECK_KINDS:
            fix.append(f"{tag}: kind must be one of {CHECK_KINDS}")

    for st in state["stories"].get("stories", []):
        tag = f"story {st.get('id')}"
        for t, rel in (st.get("track_relevance") or {}).items():
            if t not in tids:
                fix.append(f"{tag}: relevance for unknown track {t}")
            if rel not in RELEVANCE:
                fix.append(f"{tag}: relevance must be one of {list(RELEVANCE)}")
        if not st.get("raw_file_id"):
            review.append(f"{tag}: not linked to its raw story file")

    for r in state["people"].get("recommenders", []):
        for a in r.get("assignments", []):
            owner = a.get("program") or a.get("scholarship")
            if owner not in pids and owner not in sids:
                fix.append(f"recommender {r.get('id')}: assignment to unknown {owner}")
            if a.get("status", "to-ask") not in REC_STATUSES:
                fix.append(f"recommender {r.get('id')}: status must be one of {REC_STATUSES}")
    return {"fix": fix, "review": review}


# ---------------------------------------------------------------- eligibility

ELIGIBILITY_RULES = {
    "graduation_not_before": "expected graduation must be on or after `date` (summer programmes often need you to still be enrolled the next year)",
    "graduation_by": "degree must be completed by `date` (graduate programmes: before the start)",
    "study_level_in": "current study level must be one of `levels` (bachelor, master, phd)",
    "min_years_completed": "at least `years` years of study completed by `by`; `masters_meet`: true if master's students meet it automatically",
    "nationality_in": "citizens of one of `countries` only",
    "nationality_not_in": "citizens of `countries` cannot apply",
    "min_gpa": "GPA at least `value` on a `scale` scale",
    "enrolled": "must be currently enrolled in a degree programme",
    "manual": "anything else; `status` is met, not_met or unknown, decided from the page and the applicant's facts",
}


def parse_month(s) -> dt.date | None:
    """'2027', '2027-05' or '2027-05-20' -> a date (first of the month or year when not given)."""
    if not s:
        return None
    s = str(s)
    for fmt, n in (("%Y-%m-%d", 10), ("%Y-%m", 7), ("%Y", 4)):
        try:
            return dt.datetime.strptime(s[:n], fmt).date()
        except ValueError:
            continue
    return None


def applicant_facts(profile: dict) -> dict:
    app = dict(profile.get("applicant") or {})
    app.setdefault("nationality", profile.get("nationality"))
    return app


def check_rule(rule: dict, app: dict) -> tuple[str, str]:
    """Return (met | not_met | unknown, explanation)."""
    t = rule.get("type", "manual")

    def missing(fact):
        return "unknown", f"add applicant.{fact} to the profile"

    if t == "graduation_not_before":
        grad, need = parse_month(app.get("expected_graduation")), parse_month(rule.get("date"))
        if not grad:
            return missing("expected_graduation")
        ok = grad >= need if need else None
        return ("met" if ok else "not_met"), f"expected graduation {app['expected_graduation']}, needs {rule.get('date')} or later"
    if t == "graduation_by":
        grad, need = parse_month(app.get("expected_graduation")), parse_month(rule.get("date"))
        if not grad:
            return missing("expected_graduation")
        return ("met" if grad <= need else "not_met"), f"expected graduation {app['expected_graduation']}, needs {rule.get('date')} or earlier"
    if t == "study_level_in":
        lvl = app.get("study_level")
        if not lvl:
            return missing("study_level")
        levels = [x.lower() for x in rule.get("levels", [])]
        return ("met" if lvl.lower() in levels else "not_met"), f"study level {lvl}, needs one of {levels}"
    if t == "min_years_completed":
        if rule.get("masters_meet") and (app.get("study_level") or "").lower() in ("master", "phd"):
            return "met", "master's students meet this automatically"
        start, by = parse_month(app.get("study_start")), parse_month(rule.get("by"))
        if not start:
            return missing("study_start")
        if not by:
            return "unknown", "rule needs a `by` date"
        years = (by.year - start.year) + (by.month - start.month) / 12
        return ("met" if years + 1e-9 >= rule.get("years", 0) else "not_met"), f"{years:.1f} years of study by {rule['by']}, needs {rule.get('years')}"
    if t in ("nationality_in", "nationality_not_in"):
        nat = app.get("nationality")
        if not nat:
            return missing("nationality")
        listed = nat.strip().lower() in [c.strip().lower() for c in rule.get("countries", [])]
        ok = listed if t == "nationality_in" else not listed
        return ("met" if ok else "not_met"), f"nationality {nat}"
    if t == "min_gpa":
        gpa, scale = app.get("gpa"), app.get("gpa_scale")
        if gpa is None or not scale:
            return missing("gpa and applicant.gpa_scale")
        need = rule.get("value", 0) / (rule.get("scale") or scale)
        have = gpa / scale
        return ("met" if have + 1e-9 >= need else "not_met"), f"GPA {gpa}/{scale}, needs {rule.get('value')}/{rule.get('scale') or scale}"
    if t == "enrolled":
        if app.get("enrolled") is None:
            return missing("enrolled")
        return ("met" if app.get("enrolled") else "not_met"), "currently enrolled" if app.get("enrolled") else "not enrolled"
    status = rule.get("status", "unknown")
    if status not in ("met", "not_met", "unknown"):
        status = "unknown"
    return status, rule.get("note", "decided by hand")


def evaluate_eligibility(p: dict, profile: dict) -> dict:
    app = applicant_facts(profile)
    items = []
    for crit in p.get("eligibility", []) or []:
        status, why = check_rule(crit.get("rule") or {"type": "manual", "status": crit.get("status", "unknown")}, app)
        items.append({"criterion": crit.get("criterion", ""), "status": status, "why": why})
    if not items:
        overall = "check"
        summary = "eligibility not recorded"
    elif any(i["status"] == "not_met" for i in items):
        overall = "no"
        summary = "; ".join(f"{i['criterion']} ({i['why']})" for i in items if i["status"] == "not_met")
    elif any(i["status"] == "unknown" for i in items):
        overall = "check"
        summary = "; ".join(f"{i['criterion']}: {i['why']}" for i in items if i["status"] == "unknown")
    else:
        overall = "yes"
        summary = "all criteria met"
    return {"overall": overall, "summary": summary, "items": items}


# ---------------------------------------------------------------- ranking

def track_weights(track: dict) -> dict:
    w = dict(DEFAULT_WEIGHTS.get(track.get("level"), DEFAULT_WEIGHTS["masters"]))
    w.update({k: float(v) for k, v in (track.get("weights") or {}).items() if k in w})
    total = sum(w.values()) or 1.0
    return {k: v / total for k, v in w.items()}


def funding_component(p: dict, track: dict, scholarships: list[dict]) -> tuple[float, str]:
    f = p.get("funding") or {}
    ftype = f.get("type", "unknown")
    base = {"full": 1.0, "partial": 0.6, "none": 0.1}.get(ftype)
    why = ftype
    if base is None:
        base = (SUMMER_UNKNOWN_FUNDING if track.get("level") == "summer" else
                UNKNOWN_FUNDING_PRIOR.get((track.get("level"), p.get("continent")), DEFAULT_UNKNOWN_FUNDING))
        why = f"unknown (prior {base:.2f} for {track.get('level')} in {p.get('continent', '?')})"
    linked = [s for s in scholarships
              if p.get("id") in s.get("linked_programs", []) and s.get("eligible", "check") in ("yes", "check")]
    if linked and base < 1.0:
        bump = 0.3 if any(s.get("eligible") == "yes" for s in linked) else 0.15
        base = min(1.0, base + bump)
        why += f" + scholarship {', '.join(s['id'] for s in linked)}"
    return base, why


def cost_component(p: dict, profile: dict) -> tuple[float, str]:
    f = p.get("funding") or {}
    if f.get("type") == "full":
        return 1.0, "fully funded"
    c = p.get("cost") or {}
    tuition = c.get("tuition_per_year_usd")
    living = c.get("living_per_year_usd")
    if tuition is None and living is None:
        return 0.5, "cost unknown"
    tuition = 0 if (f.get("covers_tuition") or tuition is None) else tuition
    net = tuition + (living or 0)
    if f.get("stipend"):
        net = max(0, net - (f.get("stipend_usd") or living or 0))
    b = profile.get("budget") or {}
    budget = (b.get("max_tuition_per_year") or 0) + (b.get("max_living_per_year") or 0)
    if budget > 0:
        if net <= budget:
            return 1.0, f"net ${net:,.0f}/yr within budget"
        return clamp(1 - (net - budget) / budget), f"net ${net:,.0f}/yr vs budget ${budget:,.0f}"
    return clamp(1 - net / 80000), f"net ${net:,.0f}/yr"


def deadline_component(p: dict) -> tuple[float | None, str]:
    d = days_until(p.get("deadline"))
    if d is None:
        return 0.5, "deadline unknown"
    if d < 0:
        return None, f"closed {-d} days ago"
    if d < 7:
        return 0.2, f"{d} days left"
    if d < 21:
        return 0.6, f"{d} days left"
    return 1.0, f"{d} days left"


def score_program(p: dict, track: dict, profile: dict, scholarships: list[dict]) -> dict:
    w = track_weights(track)
    excluded = []
    dl, dl_why = deadline_component(p)
    if dl is None:
        excluded.append(dl_why)
        dl = 0.0
    fund, fund_why = funding_component(p, track, scholarships)
    elig = evaluate_eligibility(p, profile)
    p["eligible"] = elig
    if elig["overall"] == "no":
        excluded.append(f"not eligible: {elig['summary']}")
    if (profile.get("constraints") or {}).get("needs_full_funding") and (p.get("funding") or {}).get("type") == "none" \
            and track.get("level") != "summer":
        excluded.append("no funding, and the profile needs full funding")
    cost, cost_why = cost_component(p, profile)
    parts = {
        "funding": (fund, fund_why),
        "fit": (clamp(((p.get("fit") or {}).get("score", 2.5)) / 5), f"fit {(p.get('fit') or {}).get('score', '?')}/5"),
        "cost": (cost, cost_why),
        "reputation": (clamp((p.get("reputation", 2.5)) / 5), f"reputation {p.get('reputation', '?')}/5"),
        "location": (clamp((p.get("location", 2.5)) / 5), f"location {p.get('location', '?')}/5"),
        "deadline": (dl, dl_why),
    }
    score = sum(w[k] * parts[k][0] for k in w)
    top = sorted(((w[k] * parts[k][0], k) for k in w), reverse=True)[:2]
    return {
        "score": round(100 * score, 1),
        "excluded": excluded,
        "breakdown": {k: {"value": round(v[0], 2), "weight": round(w[k], 2), "why": v[1]} for k, v in parts.items()},
        "strengths": [k for _, k in top],
    }


def rank_all(state: dict) -> dict:
    prof = state["profile"]
    progs = state["programs"]["programs"]
    schol = state["programs"]["scholarships"]
    result = {}
    for t in prof.get("tracks", []):
        rows = []
        for p in progs:
            if p.get("track") != t.get("id") or p.get("status") == "dropped":
                continue
            s = score_program(p, t, prof, schol)
            p["score"] = s["score"]
            p["score_breakdown"] = s["breakdown"]
            p["excluded"] = s["excluded"]
            rows.append(p)
        ranked = sorted([p for p in rows if not p["excluded"]], key=lambda p: -p["score"])
        for i, p in enumerate(ranked, 1):
            p["rank"] = i
        for p in rows:
            if p["excluded"]:
                p["rank"] = None
        result[t["id"]] = {
            "track": track_label(t),
            "weights": {k: round(v, 2) for k, v in track_weights(t).items()},
            "ranked": [{"rank": p["rank"], "id": p["id"], "school": p.get("school"), "program": p.get("program"),
                        "score": p["score"]} for p in ranked],
            "excluded": [{"id": p["id"], "school": p.get("school"), "why": p["excluded"]} for p in rows if p["excluded"]],
        }
    return result


# ---------------------------------------------------------------- checklist

def default_items(p: dict) -> list[dict]:
    """Checklist items implied by a programme's requirements."""
    req = p.get("requirements") or {}
    items = [{"item": "Online application form", "kind": "form", "ref": "form"}]
    fee = p.get("app_fee") or {}
    if fee.get("amount"):
        label = f"Application fee ({fee.get('amount')} {fee.get('currency', '')})".strip()
        if fee.get("waiver") in ("available", "unknown"):
            label += ", ask about a waiver"
        items.append({"item": label, "kind": "fee", "ref": "fee"})
    items.append({"item": "CV tailored for this programme", "kind": "cv", "ref": "cv"})
    items.append({"item": "Transcript" + (f" ({req['transcript']})" if req.get("transcript") else ""), "kind": "transcript", "ref": "transcript"})
    for e in req.get("essays", []):
        limit = f", {e['limit']} {e.get('unit', 'words')}" if e.get("limit") else ""
        items.append({"item": f"{e.get('title') or e.get('type', 'essay')}{limit}", "kind": "essay", "ref": f"essay:{e.get('id')}"})
    n = req.get("letters")
    for i in range(1, (n or 0) + 1):
        items.append({"item": f"Recommendation letter {i} of {n}", "kind": "letter", "ref": f"letter:{i}"})
    for test in req.get("tests", []):
        items.append({"item": f"Test: {test}", "kind": "test", "ref": f"test:{test}"})
    if req.get("english"):
        items.append({"item": f"English: {req['english']}", "kind": "test", "ref": "english"})
    for o in req.get("other", []):
        items.append({"item": o, "kind": "other", "ref": f"other:{o}"})
    return items


def sync_checklist(state: dict, program_ids: list[str] | None = None) -> dict:
    pr = state["programs"]
    checklist = pr["checklist"]
    added, kept = [], 0
    for p in pr["programs"]:
        if program_ids and p["id"] not in program_ids:
            continue
        if p.get("status") in ("dropped",):
            continue
        existing = {c.get("ref") for c in checklist if c.get("program") == p["id"]}
        for it in default_items(p):
            if it["ref"] in existing:
                kept += 1
                continue
            c = {"id": next_id(checklist, "C", 4), "program": p["id"], "status": "todo",
                 "due": p.get("deadline"), **it}
            checklist.append(c)
            added.append(c["id"])
    return {"added": added, "already_there": kept}


# ---------------------------------------------------------------- deadlines

def deadlines_report(state: dict, within: int) -> dict:
    """One row per programme or scholarship deadline (with its open checklist items folded in),
    plus checklist items and letters whose own due date differs from it."""
    pr = state["programs"]
    progs = {p["id"]: p for p in pr["programs"]}
    schols = {s["id"]: s for s in pr["scholarships"]}
    finished = ("submitted", "admitted", "rejected", "declined", "dropped", "waitlisted", "interview", "awarded")
    open_items = {}
    rows, closed = [], []
    for c in pr["checklist"]:
        if c.get("status") in ("done", "submitted", "n/a"):
            continue
        owner_id = c.get("program") or c.get("scholarship")
        owner = progs.get(owner_id) or schols.get(owner_id) or {}
        if c.get("due") and c.get("due") != owner.get("deadline"):
            rows.append({"date": c["due"], "what": f"{c.get('item')} ({owner.get('school') or owner.get('name')})", "id": c["id"]})
        else:
            open_items.setdefault(owner_id, []).append(c.get("item"))
    for kind, pool in (("Apply", pr["programs"]), ("Scholarship", pr["scholarships"])):
        for p in pool:
            if p.get("status") in finished or not p.get("deadline"):
                continue
            name = f"{p.get('school')} - {p.get('program')}" if kind == "Apply" else p.get("name")
            d = days_until(p["deadline"])
            if d is not None and d < 0 and p.get("status", "researching") in ("researching", "shortlisted"):
                closed.append({"date": p["deadline"], "what": f"{kind}: {name}", "id": p["id"]})
                continue
            items = open_items.get(p["id"], [])
            rows.append({"date": p["deadline"], "what": f"{kind}: {name}", "id": p["id"],
                         "open_items": len(items), "items": items})
    for r in state["people"]["recommenders"]:
        for a in r.get("assignments", []):
            if a.get("status") in ("submitted", "declined"):
                continue
            owner = progs.get(a.get("program")) or schols.get(a.get("scholarship")) or {}
            if owner.get("status") in finished:
                continue
            due = a.get("due") or owner.get("deadline")
            if due:
                rows.append({"date": due, "what": f"Letter from {r.get('name')} ({a.get('status', 'to-ask')}) for {owner.get('school') or owner.get('name')}", "id": r["id"]})
    for row in rows:
        row["days_left"] = days_until(row["date"])
    rows.sort(key=lambda r: (r["days_left"] is None, r["days_left"]))
    overdue = [r for r in rows if r["days_left"] is not None and r["days_left"] < 0]
    soon = [r for r in rows if r["days_left"] is not None and 0 <= r["days_left"] <= within]
    later = [r for r in rows if r["days_left"] is not None and r["days_left"] > within]

    warnings = []
    prof = state["profile"]
    for t in prof.get("tracks", []):
        mine = [p for p in pr["programs"] if p.get("track") == t["id"] and p.get("status") != "dropped"]
        open_ = [p for p in mine if (days_until(p.get("deadline")) if p.get("deadline") else 0) >= 0]
        if mine and not open_:
            warnings.append(f"Every programme on {track_label(t)} has closed for {prof.get('intake_year')}; consider the next intake")
    for r in state["people"]["recommenders"]:
        pending = [a for a in r.get("assignments", []) if a.get("status") == "to-ask"]
        dues = [days_until(a.get("due") or (progs.get(a.get("program")) or schols.get(a.get("scholarship")) or {}).get("deadline"))
                for a in pending]
        dues = [d for d in dues if d is not None and d >= 0]
        if dues and min(dues) < 42:
            warnings.append(f"{r.get('name')} has not been asked yet and the first letter is due in {min(dues)} days; ask now (4 to 6 weeks ahead is normal)")
    return {"overdue": overdue, "due_soon": soon, "later": later, "closed": closed, "warnings": warnings}


# ---------------------------------------------------------------- stories

def select_stories(state: dict, track: str | None, prompt_type: str | None, theme: str | None, limit: int) -> list[dict]:
    res = []
    for s in state["stories"]["stories"]:
        rel = RELEVANCE.get((s.get("track_relevance") or {}).get(track, "medium"), 0.6) if track else 0.6
        if track and rel == 0:
            continue
        fit = 1.0 if (not prompt_type or prompt_type in s.get("prompt_types", [])) else 0.4
        th = 1.0 if (not theme or theme in s.get("themes", [])) else 0.5
        strength = (s.get("strength") or 3) / 5
        gaps_penalty = 0.1 * len(s.get("gaps", []))
        res.append((round(rel * fit * th * strength - gaps_penalty, 3), s))
    res.sort(key=lambda x: -x[0])
    return [{"id": s["id"], "title": s.get("title"), "match": m, "summary": s.get("summary"),
             "gaps": s.get("gaps", []), "used_in": s.get("used_in", [])} for m, s in res[:limit]]


# ---------------------------------------------------------------- cliche detector

def load_cliches(extra: list[dict] | None = None, allow: list[str] | None = None) -> dict:
    """Patterns from cliches.json (next to this script), plus the profile's extras,
    minus the IDs the profile allows."""
    try:
        data = json.loads(CLICHE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        fail(f"cannot read {CLICHE_FILE.name}: {e}")
    pats = [p for p in data.get("patterns", []) if p.get("id") not in set(allow or [])]
    for i, p in enumerate(extra or []):
        p = {"id": p.get("id") or f"user-{i + 1}", "category": p.get("category", "user"),
             "severity": p.get("severity", "fix"), "why": p.get("why", "On the applicant's own list."),
             "instead": p.get("instead", ""), **p}
        if "regex" not in p:
            p["regex"] = r"\b" + re.escape(p.get("phrase", "")) + r"\b"
        pats.append(p)
    return {"patterns": pats, "density": data.get("density_per_100_words", 1.0)}


def detect_cliches(text: str, extra=None, allow=None) -> dict:
    cfg = load_cliches(extra, allow)
    hits = []
    for p in cfg["patterns"]:
        try:
            rx = re.compile(p["regex"], re.IGNORECASE | re.MULTILINE)
        except re.error as e:
            fail(f"cliche pattern {p.get('id')} is not a valid regex: {e}")
        for m in rx.finditer(text):
            start, end = m.start(), m.end()
            line = text.count("\n", 0, start) + 1
            left = text.rfind("\n", 0, start) + 1
            right = text.find("\n", end)
            right = len(text) if right == -1 else right
            ctx_l, ctx_r = max(left, start - 50), min(right, end + 50)
            quote = ("..." if ctx_l > left else "") + text[ctx_l:ctx_r].strip() + ("..." if ctx_r < right else "")
            hits.append({"id": p["id"], "category": p.get("category"), "severity": p.get("severity", "review"),
                         "match": m.group(0).strip(), "line": line, "quote": quote,
                         "why": p.get("why", ""), "instead": p.get("instead", "")})
    hits.sort(key=lambda h: (h["line"], h["severity"] != "fix"))
    words = max(1, len(re.findall(r"\b[\w'’-]+\b", text)))
    review_hits = sum(1 for h in hits if h["severity"] == "review")
    per100 = round(100 * review_hits / words, 2)
    by_cat = {}
    for h in hits:
        by_cat[h["category"]] = by_cat.get(h["category"], 0) + 1
    return {"hits": hits, "by_category": by_cat, "review_per_100_words": per100,
            "too_dense": per100 > cfg["density"]}


# ---------------------------------------------------------------- essay check

def essay_check(text: str, limit: int | None, unit: str, avoid: list[str], style: dict | None = None) -> dict:
    fix, review = [], []
    words = len(re.findall(r"\b[\w'’-]+\b", text))
    chars = len(text)
    if limit and unit not in ("words", "characters"):
        review.append(f"limit is {limit} {unit}; check the length in the finished document")
    elif limit:
        n = words if unit == "words" else chars
        if n > limit:
            fix.append(f"{n} {unit}, over the {limit} limit by {n - limit}")
        elif n < 0.8 * limit and unit == "words":
            review.append(f"{n} words, under 80% of the {limit} limit; there is room for one more concrete detail")
    for a in avoid:
        if a and a in text:
            fix.append(f"contains '{a}', which the profile's style says to avoid ({text.count(a)}x)")
    for m in PLACEHOLDER.finditer(text):
        fix.append(f"placeholder left in: {m.group(0)}")
    cl = detect_cliches(text, (style or {}).get("cliches_extra"), (style or {}).get("cliches_allow"))
    for h in cl["hits"]:
        if h["severity"] == "fix":
            fix.append(f"cliche '{h['match']}' (line {h['line']}, {h['category']}): {h['instead']}")
    n_review = sum(1 for h in cl["hits"] if h["severity"] == "review")
    if n_review:
        review.append(f"{n_review} possible cliche(s) for the critic to judge in context; see 'cliches'")
    if cl["too_dense"]:
        review.append(f"cliche density {cl['review_per_100_words']} per 100 words is high; the essay will read as generic")
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    long_ = [s for s in sents if len(s.split()) > 40]
    if long_:
        review.append(f"{len(long_)} sentence(s) over 40 words")
    starts = [s.split()[0].lower() for s in sents if s.split()]
    if starts and starts.count("i") / len(starts) > 0.4:
        review.append("over 40% of sentences start with 'I'")
    paras = [p for p in text.split("\n\n") if p.strip()]
    return {"words": words, "characters": chars, "paragraphs": len(paras), "fix": fix, "review": review,
            "cliches": cl["hits"], "cliche_summary": {"by_category": cl["by_category"],
                                                      "review_per_100_words": cl["review_per_100_words"]}}


# ---------------------------------------------------------------- layout

def layout_plan(profile: dict) -> dict:
    year = profile.get("intake_year", "YYYY")
    folders = ["_system", "_system/_old", "_old", "1 Raw Stories", "2 Writing Samples", "3 Documents"]
    for t in profile.get("tracks", []):
        folders.append(f"4 {safe_name(track_label(t))}")
    folders += ["5 Scholarships", "6 Recommenders"]
    return {
        "root": f"Graduate Applications {year}",
        "folders": folders,
        "sheets": ["Dashboard", "Story Bank"],
        "system_files": list(STATE_FILES.values()),
    }



# ---------------------------------------------------------------- CV (tailored per programme)

CV_KIND_WEIGHT = {
    "phd": {"research": 3.0, "teaching": 1.0, "work": 1.0, "leadership": 0.5, "volunteer": 0.5},
    "summer": {"research": 3.0, "work": 1.5, "teaching": 0.8, "leadership": 0.5, "volunteer": 0.5},
    "masters": {"research": 1.5, "work": 2.0, "leadership": 1.0, "teaching": 1.0, "volunteer": 0.5},
}
CV_LIMITS = {  # max_pages -> how much to start with before fitting
    1: {"experience": 4, "projects": 2, "awards": 4, "bullets": 2},
    2: {"experience": 7, "projects": 4, "awards": 8, "bullets": 3},
}
CV_FORMATS = ["standard", "academic", "europass"]


def cv_focus(p: dict, track: dict) -> set:
    focus = {t.lower() for t in (p.get("cv_focus") or [])}
    if not focus:
        focus = {w.lower() for w in re.findall(r"[a-zA-Z]+", track.get("field", "")) if len(w) > 2}
    return focus


def _end_year(item: dict) -> int:
    e = str(item.get("end") or "")
    if e.lower() in ("present", "now", "current", ""):
        return TODAY.year + 1
    m = re.search(r"\d{4}", e)
    return int(m.group(0)) if m else 0


def score_cv_item(item: dict, focus: set, level: str) -> float:
    tags = {t.lower() for t in item.get("tags", [])}
    s = 2.0 * len(tags & focus)
    s += CV_KIND_WEIGHT.get(level, CV_KIND_WEIGHT["masters"]).get(item.get("kind", "work"), 0.5)
    s += max(0, 3 - (TODAY.year - _end_year(item))) * 0.3   # recent work counts a little more
    s += float(item.get("priority", 0))
    return round(s, 2)


def select_cv(cv: dict, p: dict, track: dict, limits: dict) -> dict:
    level = track.get("level", "masters")
    focus = cv_focus(p, track)

    def pick(items, n):
        scored = sorted(((score_cv_item(i, focus, level), idx, i) for idx, i in enumerate(items)), key=lambda x: (-x[0], x[1]))
        chosen = [dict(i, _score=sc) for sc, _, i in scored[:n]]
        chosen.sort(key=lambda i: -_end_year(i))      # show newest first
        for c in chosen:
            c["bullets"] = (c.get("bullets") or [])[:limits["bullets"]]
        return chosen, [dict(i, _score=sc) for sc, _, i in scored[n:]]

    exp, exp_left = pick(cv.get("experience", []), limits["experience"])
    proj, proj_left = pick(cv.get("projects", []), limits["projects"])
    awards = sorted(cv.get("awards", []), key=lambda a: (-(2 * len({t.lower() for t in a.get("tags", [])} & focus)), -int(a.get("year") or 0)))
    return {"experience": exp, "projects": proj, "awards": awards[:limits["awards"]],
            "dropped": [i.get("id") or i.get("title") for i in exp_left + proj_left], "focus": sorted(focus)}


def _dates(start, end) -> str:
    start, end = str(start or ""), str(end or "")
    if start and start == end:
        return start
    return " to ".join(x for x in (start, end) if x)


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TEMPLATE_SOURCES = ["education", "experience", "projects", "awards", "publications", "skills", "languages"]
TEMPLATE_FIELDS = {"title", "org", "location", "dates", "degree", "field", "school", "gpa"}


def fmt_date(s, style: str | None) -> str:
    """Format '2023-08' (or '2023', 'present', '2027-12 (expected)') per the template's date style."""
    s = str(s or "")
    if not style or not s:
        return s
    m = re.match(r"(\d{4})(?:-(\d{2}))?(.*)$", s)
    if not m:
        return s if style != "Mon YYYY" else s.capitalize()
    y, mo, rest = m.group(1), m.group(2), m.group(3)
    if style == "YYYY" or not mo:
        core = y
    elif style == "Mon YYYY":
        core = f"{MONTHS[int(mo) - 1]} {y}"
    elif style == "MM/YYYY":
        core = f"{mo}/{y}"
    else:
        core = f"{y}-{mo}"
    return core + rest


def validate_template(t: dict) -> list[str]:
    errs = []
    if not t.get("sections"):
        errs.append("template has no sections")
    for i, sec in enumerate(t.get("sections", [])):
        if not sec.get("heading"):
            errs.append(f"template section {i + 1} has no heading")
        if sec.get("source") not in TEMPLATE_SOURCES:
            errs.append(f"template section '{sec.get('heading')}' has source '{sec.get('source')}'; use one of {TEMPLATE_SOURCES}")
    for key in ("entry", "education_entry"):
        for f in re.findall(r"{(\w+)}", t.get(key, "")):
            if f not in TEMPLATE_FIELDS:
                errs.append(f"template {key} uses unknown field {{{f}}}; use {sorted(TEMPLATE_FIELDS)}")
    if t.get("date_format") and t["date_format"] not in ("Mon YYYY", "MM/YYYY", "YYYY-MM", "YYYY"):
        errs.append("template date_format must be Mon YYYY, MM/YYYY, YYYY-MM or YYYY")
    if t.get("font") and t["font"] not in ("Helvetica", "Times", "Courier"):
        errs.append(f"template font '{t['font']}' isn't available; use Helvetica, Times or Courier (the closest PDF base fonts)")
    return errs


def template_sections(cv: dict, sel: dict, t: dict) -> list[tuple[str, list[dict]]]:
    """Sections exactly as the user's template defines them: same headings, same order."""
    ds = t.get("date_format")
    sep = t.get("date_separator", " to ")

    def dates(a, b):
        a, b = fmt_date(a, ds), fmt_date(b, ds)
        return a if a and a == b else sep.join(x for x in (a, b) if x)

    def line(pattern, vals):
        txt = pattern
        for k in TEMPLATE_FIELDS:
            txt = txt.replace("{" + k + "}", str(vals.get(k) or ""))
        txt = re.sub(r"\s*([|,\-:])\s*(?=\1|$)", "", txt)    # drop separators left by empty fields
        return re.sub(r"^[\s|,\-:]+|[\s|,\-:]+$", "", re.sub(r"\s{2,}", " ", txt))

    inline = t.get("dates", "right") == "inline"
    out = []
    for sec in t["sections"]:
        src, entries = sec["source"], []
        if src == "education":
            for e in cv.get("education", []):
                d = dates(e.get("start"), e.get("end"))
                vals = {**e, "dates": d, "title": ", ".join(x for x in (e.get("degree"), e.get("field")) if x)}
                head = line(t.get("education_entry", "{degree}, {field} | {school}, {location}"), vals)
                bullets = ([f"GPA {e['gpa']}"] if e.get("gpa") and "{gpa}" not in t.get("education_entry", "") else []) + e.get("details", [])
                entries.append({"line": head, "dates": "" if inline else d, "bullets": bullets})
        elif src in ("experience", "projects"):
            kinds = set(sec.get("kinds") or [])
            pool = sel["experience"] if src == "experience" else sel["projects"]
            for i in pool:
                if kinds and i.get("kind") not in kinds:
                    continue
                d = dates(i.get("start"), i.get("end"))
                entries.append({"line": line(t.get("entry", "{title} | {org}, {location}"), {**i, "dates": d}),
                                "dates": "" if inline else d, "bullets": i.get("bullets", [])})
        elif src == "awards":
            entries = [{"line": " ".join(x for x in (a.get("title"), f"({a['detail']})" if a.get("detail") else "") if x),
                        "dates": str(a.get("year", "")), "bullets": []} for a in sel["awards"]]
        elif src == "publications":
            entries = [{"line": x.get("citation", ""), "dates": "", "bullets": []} for x in cv.get("publications", [])]
        elif src == "skills":
            entries = [{"line": f"**{k}**: {', '.join(v)}", "dates": "", "bullets": []} for k, v in (cv.get("skills") or {}).items()]
        elif src == "languages":
            entries = [{"line": f"**{l.get('language')}**: {l.get('level', '')}", "dates": "", "bullets": []} for l in cv.get("languages", [])]
        out.append((sec["heading"], [{"title": "", "sub": "", "text": e["line"], "dates": e["dates"], "bullets": e["bullets"]}
                                     for e in entries]))
    return out


def cv_sections(cv: dict, sel: dict, level: str, fmt: str) -> list[tuple[str, list[dict]]]:
    """Ordered (heading, entries). Entry: {title, sub, dates, bullets, text}."""
    if fmt == "template":
        return template_sections(cv, sel, cv["template"])
    def ent(i):
        return {"title": i.get("title", ""), "sub": ", ".join(x for x in (i.get("org"), i.get("location")) if x),
                "dates": _dates(i.get("start"), i.get("end")),
                "bullets": i.get("bullets", []), "text": i.get("detail", "")}
    edu = []
    for e in cv.get("education", []):
        line = ", ".join(x for x in (e.get("degree"), e.get("field")) if x)
        extra = []
        if e.get("gpa"):
            extra.append(f"GPA {e['gpa']}")
        extra += e.get("details", [])
        edu.append({"title": line, "sub": ", ".join(x for x in (e.get("school"), e.get("location")) if x),
                    "dates": _dates(e.get("start"), e.get("end")),
                    "bullets": extra, "text": ""})
    research = [ent(i) for i in sel["experience"] if i.get("kind") == "research"]
    other = [ent(i) for i in sel["experience"] if i.get("kind") != "research"]
    projects = [ent(i) for i in sel["projects"]]
    pubs = [{"title": "", "sub": "", "dates": str(x.get("year", "")), "bullets": [], "text": x.get("citation", "")}
            for x in cv.get("publications", [])]
    awards = [{"title": a.get("title", ""), "sub": a.get("detail", ""), "dates": str(a.get("year", "")), "bullets": [], "text": ""}
              for a in sel["awards"]]
    skills = [{"title": k, "sub": "", "dates": "", "bullets": [], "text": ", ".join(v)} for k, v in (cv.get("skills") or {}).items()]
    langs = [{"title": l.get("language", ""), "sub": "", "dates": "", "bullets": [], "text": l.get("level", "")}
             for l in cv.get("languages", [])]
    if fmt == "europass":
        return [("Education and training", edu), ("Work experience", research + other), ("Projects", projects),
                ("Publications", pubs), ("Honours and awards", awards), ("Language skills", langs), ("Digital skills", skills)]
    if fmt == "academic" or level in ("phd", "summer"):
        return [("Education", edu), ("Research experience", research), ("Publications", pubs), ("Projects", projects),
                ("Experience", other), ("Honours and awards", awards), ("Skills", skills), ("Languages", langs)]
    return [("Education", edu), ("Experience", research + other), ("Projects", projects), ("Honours and awards", awards),
            ("Publications", pubs), ("Skills", skills), ("Languages", langs)]


def cv_markdown(cv: dict, sections) -> str:
    head = cv_header_lines(cv)
    out = [f"# {head[0]}", *head[1:], ""]
    for head, entries in sections:
        if not entries:
            continue
        out.append(f"## {head}")
        for e in entries:
            line = ", ".join(x for x in (f"**{e['title']}**" if e["title"] else "", e["sub"]) if x)
            if e["text"]:
                line = (line + ": " if line else "") + e["text"]
            if e["dates"]:
                line += f" ({e['dates']})"
            out.append(line)
            out += [f"- {b}" for b in e["bullets"]]
            out.append("")
    return "\n".join(out).strip() + "\n"


def _pdf_styles(font: str = "Helvetica", size: float = 10.5):
    from reportlab.lib.styles import ParagraphStyle
    bold = {"Helvetica": "Helvetica-Bold", "Times": "Times-Bold", "Courier": "Courier-Bold"}[font]
    regular = {"Helvetica": "Helvetica", "Times": "Times-Roman", "Courier": "Courier"}[font]
    size = max(10.0, float(size))          # body text never below 10 pt
    base = ParagraphStyle("b", fontName=regular, fontSize=size, leading=size * 1.28)
    return {
        "name": ParagraphStyle("n", parent=base, fontName=bold, fontSize=size + 6.5, leading=size + 10.5),
        "contact": ParagraphStyle("c", parent=base, fontSize=9.5, leading=12, textColor="#333333"),
        "head": ParagraphStyle("h", parent=base, fontName=bold, fontSize=size + 1, leading=size * 1.4, spaceBefore=7, textColor="#1F3A5F"),
        "body": base,
        "bullet": ParagraphStyle("bl", parent=base, leftIndent=12, bulletIndent=2),
        "date": ParagraphStyle("d", parent=base, alignment=2, textColor="#444444"),
        "para": ParagraphStyle("p", parent=base, fontSize=11, leading=15, spaceAfter=8),
        "title": ParagraphStyle("t", parent=base, fontName=bold, fontSize=size + 2.5, leading=size * 1.6, spaceAfter=6),
    }


def _esc(s: str) -> str:
    s = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def _build_pdf(path: Path, flow, title: str) -> int:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate
    pages = {"n": 0}

    def count(canvas, doc):
        pages["n"] = doc.page
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title=title)
    doc.build(flow, onFirstPage=count, onLaterPages=count)
    return pages["n"]


def cv_header_lines(cv: dict) -> list[str]:
    c = cv.get("contact") or {}
    t = cv.get("template") if cv.get("_use_template") else None
    if t and t.get("header"):
        vals = {"name": c.get("name", ""), "email": c.get("email", ""), "phone": c.get("phone", ""),
                "location": c.get("location", ""), "links": " | ".join(c.get("links", []))}
        lines = []
        for raw in t["header"].split("\n"):
            for k, v in vals.items():
                raw = raw.replace("{" + k + "}", v)
            raw = re.sub(r"(\s*\|\s*){2,}", " | ", raw).strip(" |")
            if raw:
                lines.append(raw)
        return lines
    return [c.get("name", ""), " | ".join(x for x in (c.get("email"), c.get("phone"), c.get("location"), *c.get("links", [])) if x)]


def cv_pdf(cv: dict, sections, path: Path) -> int:
    from reportlab.platypus import HRFlowable, Paragraph, Spacer, Table, TableStyle
    t = cv.get("template") if cv.get("_use_template") else {}
    st = _pdf_styles(t.get("font", "Helvetica"), t.get("font_size", 10.5))
    c = cv.get("contact") or {}
    head = cv_header_lines(cv)
    flow = [Paragraph(_esc(head[0]), st["name"])] + [Paragraph(_esc(x), st["contact"]) for x in head[1:]]
    for head, entries in sections:
        if not entries:
            continue
        flow += [Paragraph(_esc(head), st["head"]), HRFlowable(width="100%", thickness=0.6, color="#1F3A5F", spaceAfter=3)]
        for e in entries:
            left = ", ".join(x for x in (f"<b>{_esc(e['title'])}</b>" if e["title"] else "", _esc(e["sub"])) if x)
            if e["text"]:
                left = (left + ": " if left else "") + _esc(e["text"])
            t = Table([[Paragraph(left, st["body"]), Paragraph(_esc(e["dates"]), st["date"])]], colWidths=["78%", "22%"])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
            flow.append(t)
            flow += [Paragraph(_esc(b), st["bullet"], bulletText="•") for b in e["bullets"]]
            flow.append(Spacer(1, 2))
    return _build_pdf(path, flow, f"CV {c.get('name', '')}")


def build_cv(state: dict, pid: str, outdir: Path, fmt: str | None, max_pages: int | None) -> dict:
    cv = state["cv"]
    if not cv.get("contact") or not cv.get("education"):
        fail("cv.json has no contact or education yet; build it from the CV in 3 Documents first")
    p = find(state["programs"]["programs"], pid) or find(state["programs"]["scholarships"], pid)
    if not p:
        fail(f"no programme {pid}")
    track = track_by_id(state["profile"], p.get("track", "")) or {"level": "masters", "field": ""}
    template = cv.get("template")
    note = ""
    if template and not fmt:
        errs = validate_template(template)
        if errs:
            fail("the CV template in cv.json is invalid", problems=errs)
        fmt = "template"
        if p.get("cv_format") and p.get("cv_format") != "standard":
            note = (f"{p.get('school') or p.get('name')} asks for a {p['cv_format']} CV; built with your template. "
                    f"Rebuild with --format {p['cv_format']} if the programme requires its format.")
    fmt = fmt or p.get("cv_format") or "standard"
    if fmt not in CV_FORMATS + ["template"]:
        fail(f"cv format must be one of {CV_FORMATS} (or your template)")
    cv = dict(cv, _use_template=(fmt == "template"))
    max_pages = max_pages or p.get("cv_max_pages") or (template or {}).get("max_pages") \
        or (1 if track.get("level") == "summer" else 2)
    limits = dict(CV_LIMITS.get(max_pages, CV_LIMITS[2]))
    outdir.mkdir(parents=True, exist_ok=True)
    stem = safe_name(f"CV {p.get('school') or p.get('name', pid)}")
    pdf = outdir / f"{stem}.pdf"
    trimmed = []
    for _ in range(40):
        sel = select_cv(cv, p, track, limits)
        sections = cv_sections(cv, sel, track.get("level", "masters"), fmt)
        pages = cv_pdf(cv, sections, pdf)
        if pages <= max_pages:
            break
        # Too long: cut content, never shrink the type. Least relevant first.
        if limits["projects"] > 1:
            limits["projects"] -= 1; trimmed.append("one project")
        elif limits["awards"] > 2:
            limits["awards"] -= 1; trimmed.append("one award")
        elif limits["bullets"] > 1:
            limits["bullets"] -= 1; trimmed.append("bullets per entry")
        elif limits["experience"] > 2:
            limits["experience"] -= 1; trimmed.append("one experience entry")
        else:
            break
    md = outdir / f"{stem}.md"
    md.write_text(cv_markdown(cv, sections), encoding="utf-8")
    return {"pdf": str(pdf), "markdown": str(md), "pages": pages, "max_pages": max_pages, "format": fmt, "note": note,
            "fits": pages <= max_pages, "focus": sel["focus"], "dropped": sel["dropped"], "trimmed": trimmed,
            "included": [i.get("id") or i.get("title") for i in sel["experience"] + sel["projects"]]}


def text_pdf(md_text: str, path: Path, title: str = "", name: str = "") -> int:
    from reportlab.platypus import Paragraph
    st = _pdf_styles()
    flow = []
    if name:
        flow.append(Paragraph(_esc(name), st["contact"]))
    if title:
        flow.append(Paragraph(_esc(title), st["title"]))
    for para in [x.strip() for x in md_text.split("\n\n") if x.strip()]:
        if para.startswith("#"):
            flow.append(Paragraph(_esc(para.lstrip("# ")), st["title"]))
        elif all(l.strip().startswith(("- ", "* ")) for l in para.splitlines()):
            flow += [Paragraph(_esc(l.strip()[2:]), st["bullet"], bulletText="•") for l in para.splitlines()]
        else:
            flow.append(Paragraph(_esc(" ".join(para.splitlines())), st["para"]))
    return _build_pdf(path, flow, title or "Document")


# ---------------------------------------------------------------- scan and readiness

SCAN_FOLDERS = {"1 Raw Stories": "stories", "2 Writing Samples": "samples", "3 Documents": "documents"}
DOC_KINDS = ["cv", "cv-template", "transcript", "english-test", "test-score", "passport", "diploma", "certificate", "other"]


def scan_files(profile: dict, files: list[dict]) -> dict:
    seen = (profile.get("drive") or {}).get("seen", {})
    res = {"new": [], "changed": [], "unchanged": 0}
    for f in files:
        key = f.get("id")
        if not key:
            continue
        folder = SCAN_FOLDERS.get(f.get("folder", ""), f.get("folder", "other"))
        row = {"id": key, "title": f.get("title"), "folder": folder, "modified": f.get("modifiedTime")}
        if key not in seen:
            res["new"].append(row)
        elif str(seen[key]) != str(f.get("modifiedTime")):
            res["changed"].append(row)
        else:
            res["unchanged"] += 1
    return res


def readiness(state: dict) -> list[dict]:
    pr = state["programs"]
    prof = state["profile"]
    docs = {d.get("kind") for d in prof.get("documents", [])}
    people = state["people"]["recommenders"]
    rows = []
    for p in pr["programs"] + pr["scholarships"]:
        if p.get("status") not in ("shortlisted", "applying"):
            continue
        owner_key = "program" if p in pr["programs"] else "scholarship"
        items = [c for c in pr["checklist"] if c.get(owner_key) == p["id"]]
        done, drafted, ready, you = [], [], [], []
        for c in items:
            st, kind = c.get("status", "todo"), c.get("kind")
            if st in ("done", "submitted", "n/a"):
                done.append(c["item"])
            elif st in ("drafting", "ready"):
                drafted.append(c["item"])
            elif kind == "transcript" and "transcript" in docs:
                ready.append(c["item"] + " (file in 3 Documents)")
            elif kind == "test" and ({"english-test", "test-score"} & docs):
                ready.append(c["item"] + " (score in 3 Documents; check it meets the requirement)")
            elif kind in ("essay", "cv", "proposal"):
                drafted.append(c["item"] + " (not drafted yet)")
            else:
                you.append(c["item"])
        letters = []
        for r in people:
            for a in r.get("assignments", []):
                if a.get(owner_key) == p["id"]:
                    letters.append(f"{r.get('name')}: {a.get('status', 'to-ask')}")
        elig = evaluate_eligibility(p, prof)["overall"] if p in pr["programs"] else p.get("eligible", "check")
        d = days_until(p.get("deadline"))
        rows.append({"id": p["id"], "name": p.get("name") or f"{p.get('school')} - {p.get('program')}",
                     "deadline": p.get("deadline"), "days_left": d, "eligible": elig,
                     "done": done, "drafts": drafted, "ready_to_upload": ready, "needs_you": you,
                     "letters": letters, "complete": not (drafted or ready or you) and bool(items)})
    rows.sort(key=lambda r: (r["days_left"] is None, r["days_left"] if r["days_left"] is not None else 0))
    return rows


# ---------------------------------------------------------------- rendering (xlsx)

def render(state: dict, outdir: Path) -> list[str]:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        fail("openpyxl is missing: pip install openpyxl", code=2)

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1F3A5F")
    warn_fill = PatternFill("solid", fgColor="FCE8E6")
    soon_fill = PatternFill("solid", fgColor="FEF7E0")
    done_fill = PatternFill("solid", fgColor="E6F4EA")

    def sheet(wb, title, header, rows, widths=None):
        ws = wb.create_sheet(title[:31])
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill = head_font, head_fill
            c.alignment = Alignment(vertical="center", wrap_text=True)
        for r in rows:
            ws.append(["" if v is None else v for v in r])
        ws.freeze_panes = "A2"
        for i, h in enumerate(header, 1):
            w = (widths or {}).get(h) or min(60, max(10, len(str(h)) + 2,
                                                     *(len(str(r[i - 1])) + 2 for r in rows[:200] if i - 1 < len(r))))
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=True)
        return ws

    prof, pr, ppl = state["profile"], state["programs"], state["people"]
    progs = {p["id"]: p for p in pr["programs"]}
    rank_all(state)
    dl = deadlines_report(state, 14)
    val = validate_state(state)

    wb = Workbook()
    wb.remove(wb.active)

    ov = []
    ov.append(["Applicant", prof.get("name", "")])
    ov.append(["Intake year", prof.get("intake_year", "")])
    ov.append(["Updated", TODAY.isoformat()])
    for t in prof.get("tracks", []):
        mine = [p for p in pr["programs"] if p.get("track") == t["id"]]
        by = {}
        for p in mine:
            by[p.get("status", "researching")] = by.get(p.get("status", "researching"), 0) + 1
        ov.append([track_label(t), ", ".join(f"{v} {k}" for k, v in by.items()) or "no programmes yet"])
    ov.append(["", ""])
    ov.append(["Overdue", len(dl["overdue"])])
    ov.append(["Due in 14 days", len(dl["due_soon"])])
    ov.append(["Closed before applying", len(dl["closed"])])
    for w in dl["warnings"] + val["fix"][:10]:
        ov.append(["Warning", w])
    for r in (dl["overdue"] + dl["due_soon"])[:15]:
        ov.append([f"{r['date']} ({r['days_left']}d)", r["what"]])
    ws = sheet(wb, "Overview", ["Item", "Detail"], ov, {"Item": 26, "Detail": 90})
    for row in ws.iter_rows(min_row=2):
        if row[0].value == "Warning":
            for c in row:
                c.fill = warn_fill

    for t in prof.get("tracks", []):
        mine = [p for p in pr["programs"] if p.get("track") == t["id"] and p.get("status") != "dropped"]
        mine.sort(key=lambda p: (p.get("rank") is None, p.get("rank") or 0, -(p.get("score") or 0)))
        rows = []
        for p in mine:
            f = p.get("funding") or {}
            fee = p.get("app_fee") or {}
            rows.append([
                p.get("rank") or "excluded", p.get("score"), (p.get("eligible") or {}).get("overall", "check"),
                p.get("school"), p.get("program"),
                p.get("country"), p.get("deadline"), p.get("status", "researching"),
                f.get("type", "unknown"), f.get("detail", ""),
                (p.get("fit") or {}).get("score"), (p.get("fit") or {}).get("why", ""),
                f"{fee.get('amount', '')} {fee.get('currency', '')}".strip(), fee.get("waiver", ""),
                "; ".join(p.get("excluded") or []), p.get("url", ""),
            ])
        ws = sheet(wb, f"Rank {safe_name(track_label(t))}",
                   ["Rank", "Score", "Eligible", "School", "Programme", "Country", "Deadline", "Status", "Funding",
                    "Funding detail", "Fit /5", "Why it fits", "Fee", "Fee waiver", "Excluded because", "Link"], rows,
                   {"Funding detail": 40, "Why it fits": 50, "Excluded because": 35, "Link": 40})

    rows = []
    for c in sorted(pr["checklist"], key=lambda c: (c.get("due") or "9999", c.get("program") or "")):
        owner = progs.get(c.get("program")) or find(pr["scholarships"], c.get("scholarship")) or {}
        tr = track_by_id(prof, owner.get("track", "")) or {}
        rows.append([owner.get("school") or owner.get("name"), owner.get("program", ""), track_label(tr) if tr else "",
                     c.get("item"), c.get("kind"), c.get("status"), c.get("due"), days_until(c.get("due")), c.get("notes", ""), c.get("id")])
    ws = sheet(wb, "Checklist", ["School", "Programme", "Track", "Item", "Kind", "Status", "Due", "Days left", "Notes", "ID"], rows,
               {"Item": 45, "Notes": 40})
    for row in ws.iter_rows(min_row=2):
        st, days = row[5].value, row[7].value
        if st in ("done", "submitted", "n/a"):
            fill = done_fill
        elif isinstance(days, int) and days < 0:
            fill = warn_fill
        elif isinstance(days, int) and days <= 14:
            fill = soon_fill
        else:
            continue
        for c in row:
            c.fill = fill

    rows = [[r["date"], r["days_left"], r["what"], r["id"]] for r in dl["overdue"] + dl["due_soon"] + dl["later"]]
    sheet(wb, "Deadlines", ["Date", "Days left", "What", "ID"], rows, {"What": 80})

    rows = []
    for s in pr["scholarships"]:
        rows.append([s.get("name"), s.get("provider"), ", ".join(track_label(track_by_id(prof, t) or {"label": t}) for t in s.get("tracks", [])),
                     s.get("eligible", "check"), s.get("covers", ""), s.get("deadline"), s.get("status", "researching"),
                     ", ".join((progs.get(x) or {}).get("school", x) for x in s.get("linked_programs", [])), s.get("url", "")])
    sheet(wb, "Scholarships", ["Name", "Provider", "Tracks", "Eligible", "Covers", "Deadline", "Status", "Works with", "Link"], rows,
          {"Covers": 40, "Link": 40})

    rows = []
    for r in ppl["recommenders"]:
        for a in r.get("assignments", []) or [{}]:
            owner = progs.get(a.get("program")) or find(pr["scholarships"], a.get("scholarship")) or {}
            rows.append([r.get("name"), r.get("role", ""), r.get("email", ""), owner.get("school") or owner.get("name") or "",
                         a.get("status", ""), a.get("due") or owner.get("deadline"), r.get("emphasis", "")])
    sheet(wb, "Recommenders", ["Name", "Role", "Email", "For", "Status", "Due", "What to emphasise"], rows,
          {"What to emphasise": 50})

    rows = []
    for p in pr["programs"]:
        for s in p.get("sources", []):
            rows.append([p.get("school"), p.get("program"), s.get("about", ""), s.get("url"), s.get("checked"),
                         -(days_until(s.get("checked")) or 0) if s.get("checked") else ""])
    for sc in pr["scholarships"]:
        for s in sc.get("sources", []):
            rows.append([sc.get("name"), "scholarship", s.get("about", ""), s.get("url"), s.get("checked"),
                         -(days_until(s.get("checked")) or 0) if s.get("checked") else ""])
    sheet(wb, "Sources", ["For", "Programme", "Fact", "Link", "Checked", "Days ago"], rows, {"Link": 60})

    rows = [["Name", prof.get("name", "")], ["Intake year", prof.get("intake_year", "")],
            ["Current institution", prof.get("current_institution", "")], ["Nationality", prof.get("nationality", "")]]
    for t in prof.get("tracks", []):
        rows.append([f"Track {t['id']}", f"{track_label(t)}; continents: {', '.join(t.get('continents', []))}"
                     + (f"; countries: {', '.join(t['countries'])}" if t.get("countries") else "")])
        rows.append([f"Weights {t['id']}", ", ".join(f"{k} {v:.0%}" for k, v in track_weights(t).items())])
    b = prof.get("budget") or {}
    if b:
        rows.append(["Budget (USD/yr)", f"tuition {b.get('max_tuition_per_year', '?')}, living {b.get('max_living_per_year', '?')}"])
    for k, v in (prof.get("constraints") or {}).items():
        rows.append([k.replace("_", " "), str(v)])
    sheet(wb, "Profile", ["Field", "Value"], rows, {"Field": 26, "Value": 90})

    outdir.mkdir(parents=True, exist_ok=True)
    dash = outdir / "Dashboard.xlsx"
    wb.save(dash)

    wb2 = Workbook()
    wb2.remove(wb2.active)
    tracks = prof.get("tracks", [])
    rows = []
    for s in state["stories"]["stories"]:
        rel = [(s.get("track_relevance") or {}).get(t["id"], "") for t in tracks]
        rows.append([s.get("id"), s.get("title"), s.get("summary"), s.get("role"), s.get("outcome"),
                     ", ".join(s.get("themes", [])), ", ".join(s.get("prompt_types", [])), *rel,
                     s.get("strength"), "; ".join(s.get("gaps", [])),
                     ", ".join(f"{(progs.get(u.get('program')) or {}).get('school', u.get('program'))}/{u.get('essay')}" for u in s.get("used_in", [])),
                     s.get("raw_title", "")])
    sheet(wb2, "Stories", ["ID", "Title", "Summary", "My role", "Outcome", "Themes", "Fits prompts",
                           *[f"Relevance: {track_label(t)}" for t in tracks], "Strength /5", "Missing details", "Used in", "Raw file"],
          rows, {"Summary": 60, "My role": 40, "Outcome": 40, "Missing details": 40})
    bank = outdir / "Story Bank.xlsx"
    wb2.save(bank)
    return [str(dash), str(bank)]


# ---------------------------------------------------------------- commands

def cmd_init(a):
    folder = Path(a.state)
    if (folder / STATE_FILES["profile"]).exists() and not a.force:
        fail("profile.json already exists here; use 'profile set' to change it, or --force to start over")
    answers = read_json_arg(a.profile)
    state = blank_state()
    prof = state["profile"]
    deep_merge(prof, answers)
    prof["version"] = VERSION
    for i, t in enumerate(prof.get("tracks", []), 1):
        t.setdefault("id", f"T{i}")
        t.setdefault("label", track_label(t))
        t.setdefault("countries", [])
    prof.setdefault("created", TODAY.isoformat())
    v = validate_state(state)
    if v["fix"]:
        out({"ok": False, "problems": v["fix"]}, 1)
    written = save_state(folder, state, list(STATE_FILES))
    out({"ok": True, "written": written, "layout": layout_plan(prof)})


def cmd_layout(a):
    out({"ok": True, **layout_plan(load_state(Path(a.state))["profile"])})


def cmd_profile_set(a):
    folder = Path(a.state)
    state = load_state(folder)
    for k, v in parse_sets(a.set):
        set_dotted(state["profile"], k, v)
    if a.add_track:
        t = read_json_arg(a.add_track)
        t.setdefault("id", next_id(state["profile"]["tracks"], "T", 1))
        t.setdefault("label", track_label(t))
        state["profile"]["tracks"].append(t)
    v = validate_state(state)
    if v["fix"] and any(x.startswith(("profile", "track")) for x in v["fix"]):
        out({"ok": False, "problems": [x for x in v["fix"] if x.startswith(("profile", "track"))]}, 1)
    out({"ok": True, "written": save_state(folder, state, ["profile"]), "tracks": state["profile"]["tracks"]})


def _upsert(items, obj, prefix, width):
    if obj.get("id") and find(items, obj["id"]):
        deep_merge(find(items, obj["id"]), obj)
        return obj["id"], "updated"
    obj.setdefault("id", next_id(items, prefix, width))
    items.append(obj)
    return obj["id"], "added"


def cmd_upsert(a):
    folder = Path(a.state)
    state = load_state(folder)
    data = read_json_arg(a.json)
    items = data if isinstance(data, list) else [data]
    kind = a.kind
    spec = {
        "program": ("programs", "programs", "P", 3),
        "scholarship": ("programs", "scholarships", "SCH", 2),
        "story": ("stories", "stories", "S", 2),
        "recommender": ("people", "recommenders", "R", 1),
        "check": ("programs", "checklist", "C", 4),
    }[kind]
    store, key, prefix, width = spec
    done = []
    for obj in items:
        if kind == "program":
            if not obj.get("id"):
                dup = next((p for p in state["programs"]["programs"]
                            if p.get("school", "").lower() == obj.get("school", "").lower()
                            and p.get("program", "").lower() == obj.get("program", "").lower()
                            and p.get("track") == obj.get("track")), None)
                if dup:
                    obj["id"] = dup["id"]
            obj.setdefault("status", "researching")
        if kind == "story":
            obj.setdefault("updated", TODAY.isoformat())
        i, what = _upsert(state[store][key], obj, prefix, width)
        if kind == "program":
            find(state[store][key], i)["folder_name"] = program_folder_name(find(state[store][key], i))
        done.append({"id": i, "result": what})
    v = validate_state(state)
    written = save_state(folder, state, [store])
    out({"ok": not v["fix"], "items": done, "written": written, "fix": v["fix"]}, 0 if not v["fix"] else 1)


def cmd_set(a):
    folder = Path(a.state)
    state = load_state(folder)
    pools = [("programs", "programs"), ("programs", "scholarships"), ("programs", "checklist"),
             ("stories", "stories"), ("people", "recommenders")]
    for store, key in pools:
        obj = find(state[store][key], a.id)
        if obj:
            for k, v in parse_sets(a.set):
                set_dotted(obj, k, v)
            if key == "stories":
                obj["updated"] = TODAY.isoformat()
            v = validate_state(state)
            written = save_state(folder, state, [store])
            out({"ok": not v["fix"], "item": obj, "written": written, "fix": v["fix"]}, 0 if not v["fix"] else 1)
    fail(f"no item with id {a.id}")


def cmd_assign(a):
    folder = Path(a.state)
    state = load_state(folder)
    r = find(state["people"]["recommenders"], a.recommender)
    if not r:
        fail(f"no recommender {a.recommender}")
    r.setdefault("assignments", [])
    for target in a.to:
        field = "scholarship" if target.startswith("SCH") else "program"
        if not any(x.get(field) == target for x in r["assignments"]):
            r["assignments"].append({field: target, "status": a.status})
    out({"ok": True, "recommender": r, "written": save_state(folder, state, ["people"])})


def cmd_use(a):
    folder = Path(a.state)
    state = load_state(folder)
    for sid in a.stories:
        s = find(state["stories"]["stories"], sid)
        if not s:
            fail(f"no story {sid}")
        s.setdefault("used_in", [])
        u = {"program": a.program, "essay": a.essay}
        if u not in s["used_in"]:
            s["used_in"].append(u)
    out({"ok": True, "written": save_state(folder, state, ["stories"])})


def cmd_validate(a):
    v = validate_state(load_state(Path(a.state)))
    out({"ok": not v["fix"], **v}, 0 if not v["fix"] else 1)


def cmd_eligibility(a):
    state = load_state(Path(a.state))
    prof = state["profile"]
    pool = state["programs"]["programs"] + state["programs"]["scholarships"]
    rows = []
    for p in pool:
        if a.ids and p.get("id") not in a.ids:
            continue
        e = evaluate_eligibility(p, prof)
        rows.append({"id": p.get("id"), "name": p.get("name") or f"{p.get('school')} - {p.get('program')}", **e})
    out({"ok": True, "applicant": applicant_facts(prof), "results": rows, "rule_types": ELIGIBILITY_RULES})


def cmd_cv(a):
    folder = Path(a.state)
    state = load_state(folder)
    if a.ids == ["all"]:
        ids = [p["id"] for p in state["programs"]["programs"] if p.get("status") in ("shortlisted", "applying")]
    else:
        ids = a.ids
    results = []
    for pid in ids:
        results.append({"id": pid, **build_cv(state, pid, Path(a.out), a.format, a.max_pages)})
    bad = [r for r in results if not r["fits"]]
    out({"ok": not bad, "cvs": results}, 0 if not bad else 1)


def cmd_template(a):
    folder = Path(a.state)
    state = load_state(folder)
    if a.json:
        t = read_json_arg(a.json)
        errs = validate_template(t)
        if errs:
            out({"ok": False, "problems": errs}, 1)
        state["cv"]["template"] = t
        written = save_state(folder, state, ["cv"])
    else:
        t = state["cv"].get("template")
        if not t:
            fail("no template in cv.json yet")
        errs, written = validate_template(t), []
        if errs:
            out({"ok": False, "problems": errs}, 1)
    out({"ok": True, "headings": [x["heading"] for x in t["sections"]], "entry": t.get("entry"),
         "date_example": fmt_date("2026-01", t.get("date_format")), "written": written})


def cmd_pdf(a):
    text = Path(a.file).read_text(encoding="utf-8")
    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pages = text_pdf(text, out_path, a.title or "", a.name or "")
    over = a.max_pages and pages > a.max_pages
    res = {"ok": not over, "pdf": str(out_path), "pages": pages, "max_pages": a.max_pages}
    if over:
        res["fix"] = [f"{pages} pages, over the {a.max_pages}-page limit: cut text, don't shrink the type"]
    out(res, 0 if not over else 1)


def cmd_scan(a):
    folder = Path(a.state)
    state = load_state(folder)
    files = read_json_arg(a.files)
    res = scan_files(state["profile"], files)
    written = []
    if a.commit:
        drive = state["profile"].setdefault("drive", {})
        seen = drive.setdefault("seen", {})
        for f in files:
            if f.get("id"):
                seen[f["id"]] = f.get("modifiedTime")
        drive["last_scan"] = dt.datetime.now().isoformat(timespec="minutes")
        written = save_state(folder, state, ["profile"])
    out({"ok": True, **res, "written": written})


def cmd_doc(a):
    folder = Path(a.state)
    state = load_state(folder)
    if a.kind not in DOC_KINDS:
        fail(f"kind must be one of {DOC_KINDS}")
    docs = state["profile"].setdefault("documents", [])
    docs[:] = [d for d in docs if d.get("file_id") != a.file_id]
    docs.append({"kind": a.kind, "file_id": a.file_id, "title": a.title, "note": a.note or "", "recorded": TODAY.isoformat()})
    out({"ok": True, "documents": docs, "written": save_state(folder, state, ["profile"])})


def cmd_readiness(a):
    rows = readiness(load_state(Path(a.state)))
    out({"ok": True, "programmes": rows,
         "summary": {"programmes": len(rows), "complete": sum(r["complete"] for r in rows),
                     "needs_you": sorted({x for r in rows for x in r["needs_you"]})}})


def cmd_rank(a):
    folder = Path(a.state)
    state = load_state(folder)
    res = rank_all(state)
    written = save_state(folder, state, ["programs"]) if not a.dry_run else []
    out({"ok": True, "tracks": res, "written": written})


def cmd_checklist(a):
    folder = Path(a.state)
    state = load_state(folder)
    res = sync_checklist(state, a.program)
    out({"ok": True, **res, "written": save_state(folder, state, ["programs"])})


def cmd_deadlines(a):
    out({"ok": True, **deadlines_report(load_state(Path(a.state)), a.within)})


def cmd_stories(a):
    state = load_state(Path(a.state))
    res = select_stories(state, a.track, a.prompt_type, a.theme, a.limit)
    gaps = [{"id": s["id"], "title": s.get("title"), "gaps": s["gaps"]} for s in state["stories"]["stories"] if s.get("gaps")]
    out({"ok": True, "stories": res, "with_gaps": gaps if a.gaps else None})


def cmd_essay(a):
    state = load_state(Path(a.state)) if a.state else blank_state()
    text = Path(a.file).read_text(encoding="utf-8")
    limit, unit = a.limit, a.unit
    if a.program and a.essay and a.state:
        p = find(state["programs"]["programs"], a.program) or find(state["programs"]["scholarships"], a.program)
        e = next((e for e in ((p or {}).get("requirements") or {}).get("essays", []) if e.get("id") == a.essay), None)
        if e:
            if not limit:
                limit, unit = e.get("limit"), e.get("unit", unit)
    style = state["profile"].get("style") or {}
    res = essay_check(text, limit, unit, style.get("avoid", []), style)
    out({"ok": not res["fix"], "limit": limit, "unit": unit, **res}, 0 if not res["fix"] else 1)


def cmd_cliches(a):
    state = load_state(Path(a.state)) if a.state else blank_state()
    style = state["profile"].get("style") or {}
    res = detect_cliches(Path(a.file).read_text(encoding="utf-8"), style.get("cliches_extra"), style.get("cliches_allow"))
    must = [h for h in res["hits"] if h["severity"] == "fix"]
    out({"ok": not must, **res}, 0 if not must else 1)


def cmd_render(a):
    state = load_state(Path(a.state))
    files = render(state, Path(a.out))
    out({"ok": True, "files": files})


def cmd_folder_name(a):
    state = load_state(Path(a.state))
    p = find(state["programs"]["programs"], a.id) or find(state["programs"]["scholarships"], a.id)
    if not p:
        fail(f"no item {a.id}")
    name = program_folder_name(p) if "school" in p else safe_name(p.get("name", a.id))
    tr = track_by_id(state["profile"], p.get("track", ""))
    parent = f"4 {safe_name(track_label(tr))}" if tr else "5 Scholarships"
    out({"ok": True, "parent": parent, "name": name})


def main(argv=None):
    ap = argparse.ArgumentParser(prog="grad.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--state", default=".", help="local folder holding the _system JSON files")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create the state from the setup answers")
    p.add_argument("--profile", required=True, help="JSON (inline, file or -)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("layout", help="folder names to create in Drive")
    p.set_defaults(fn=cmd_layout)

    p = sub.add_parser("profile", help="change the profile")
    p.add_argument("--set", action="append", default=[], help="dotted.key=value (JSON values allowed)")
    p.add_argument("--add-track", help="JSON for a new track")
    p.set_defaults(fn=cmd_profile_set)

    p = sub.add_parser("upsert", help="add or update programmes, scholarships, stories, recommenders, checklist items")
    p.add_argument("kind", choices=["program", "scholarship", "story", "recommender", "check"])
    p.add_argument("--json", required=True, help="one object or a list (inline, file or -)")
    p.set_defaults(fn=cmd_upsert)

    p = sub.add_parser("set", help="change fields of one item by ID")
    p.add_argument("id")
    p.add_argument("--set", action="append", required=True)
    p.set_defaults(fn=cmd_set)

    p = sub.add_parser("assign", help="assign a recommender to programmes or scholarships")
    p.add_argument("recommender")
    p.add_argument("--to", nargs="+", required=True)
    p.add_argument("--status", default="to-ask", choices=REC_STATUSES)
    p.set_defaults(fn=cmd_assign)

    p = sub.add_parser("use", help="record that stories were used in an essay")
    p.add_argument("--stories", nargs="+", required=True)
    p.add_argument("--program", required=True)
    p.add_argument("--essay", required=True)
    p.set_defaults(fn=cmd_use)

    p = sub.add_parser("validate", help="check the state for errors and stale facts")
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("eligibility", help="check each programme's eligibility criteria against the applicant's facts")
    p.add_argument("ids", nargs="*")
    p.set_defaults(fn=cmd_eligibility)

    p = sub.add_parser("cv", help="build a tailored CV (PDF + Markdown) per programme, fitted to its page limit")
    p.add_argument("ids", nargs="+", help="programme IDs, or 'all' for every shortlisted or applying one")
    p.add_argument("--out", required=True)
    p.add_argument("--format", choices=CV_FORMATS)
    p.add_argument("--max-pages", type=int)
    p.set_defaults(fn=cmd_cv)

    p = sub.add_parser("template", help="save or check the applicant's own CV template (every tailored CV follows it)")
    p.add_argument("--json", help="template JSON to save (inline, file or -); omit to check the saved one")
    p.set_defaults(fn=cmd_template)

    p = sub.add_parser("pdf", help="turn a Markdown essay or letter into a PDF and count its pages")
    p.add_argument("file")
    p.add_argument("--out", required=True)
    p.add_argument("--title")
    p.add_argument("--name", help="applicant name printed at the top")
    p.add_argument("--max-pages", type=int)
    p.set_defaults(fn=cmd_pdf)

    p = sub.add_parser("scan", help="compare a Drive file listing with what was processed before")
    p.add_argument("--files", required=True, help="JSON list of {id, title, modifiedTime, folder}")
    p.add_argument("--commit", action="store_true", help="remember these files as processed")
    p.set_defaults(fn=cmd_scan)

    p = sub.add_parser("doc", help="record a document from 3 Documents (CV, transcript, test score...)")
    p.add_argument("kind")
    p.add_argument("--file-id", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--note")
    p.set_defaults(fn=cmd_doc)

    p = sub.add_parser("readiness", help="per programme: what is done, drafted, ready to upload, and what needs the applicant")
    p.set_defaults(fn=cmd_readiness)

    p = sub.add_parser("rank", help="score and rank programmes per track")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_rank)

    p = sub.add_parser("checklist", help="create checklist items from programme requirements")
    p.add_argument("--program", nargs="*")
    p.set_defaults(fn=cmd_checklist)

    p = sub.add_parser("deadlines", help="what is overdue, due soon and later")
    p.add_argument("--within", type=int, default=14)
    p.set_defaults(fn=cmd_deadlines)

    p = sub.add_parser("stories", help="pick stories for a prompt")
    p.add_argument("--track")
    p.add_argument("--prompt-type", choices=ESSAY_TYPES)
    p.add_argument("--theme")
    p.add_argument("--limit", type=int, default=6)
    p.add_argument("--gaps", action="store_true", help="also list stories with missing details")
    p.set_defaults(fn=cmd_stories)

    p = sub.add_parser("essay-check", help="check a draft against its limit and the style rules")
    p.add_argument("file")
    p.add_argument("--program")
    p.add_argument("--essay")
    p.add_argument("--limit", type=int)
    p.add_argument("--unit", default="words", choices=["words", "characters"])
    p.set_defaults(fn=cmd_essay)

    p = sub.add_parser("cliches", help="find cliches and AI-sounding phrases in a draft, with line and context")
    p.add_argument("file")
    p.set_defaults(fn=cmd_cliches)

    p = sub.add_parser("render", help="build Dashboard.xlsx and Story Bank.xlsx")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("folder-name", help="Drive folder name and parent for a programme or scholarship")
    p.add_argument("id")
    p.set_defaults(fn=cmd_folder_name)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
