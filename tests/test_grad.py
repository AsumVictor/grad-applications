"""Tests for shared/grad.py. Run: python -m pytest -q"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared"))
import grad  # noqa: E402

EX = ROOT / "examples"
FIXED_TODAY = dt.date(2026, 12, 10)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(grad, "TODAY", FIXED_TODAY)


def run(state, *args, ok_codes=(0,)):
    """Run the CLI in-process and return its JSON."""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            grad.main(["--state", str(state), *args])
            code = 0
        except SystemExit as e:
            code = e.code
    assert code in ok_codes, buf.getvalue()
    return json.loads(buf.getvalue())


@pytest.fixture
def state(tmp_path):
    run(tmp_path, "init", "--profile", str(EX / "setup-answers.json"))
    run(tmp_path, "upsert", "program", "--json", str(EX / "programs.json"))
    run(tmp_path, "upsert", "scholarship", "--json", str(EX / "scholarships.json"))
    run(tmp_path, "upsert", "story", "--json", str(EX / "stories.json"))
    run(tmp_path, "upsert", "recommender", "--json", str(EX / "recommenders.json"))
    return tmp_path


def test_init_assigns_tracks_and_layout(tmp_path):
    res = run(tmp_path, "init", "--profile", str(EX / "setup-answers.json"))
    prof = json.loads((tmp_path / "profile.json").read_text())
    assert [t["id"] for t in prof["tracks"]] == ["T1", "T2", "T3"]
    assert res["layout"]["root"] == "Graduate Applications 2027"
    assert "4 Masters - Computer Science" in res["layout"]["folders"]
    assert "4 PhD - Cyber Security" in res["layout"]["folders"]


def test_init_refuses_to_overwrite(tmp_path):
    run(tmp_path, "init", "--profile", str(EX / "setup-answers.json"))
    res = run(tmp_path, "init", "--profile", str(EX / "setup-answers.json"), ok_codes=(2,))
    assert "already exists" in res["error"]


def test_init_rejects_bad_continent(tmp_path):
    bad = {"intake_year": 2027, "tracks": [{"level": "phd", "field": "CS", "continents": ["Antarctica"]}]}
    res = run(tmp_path, "init", "--profile", json.dumps(bad), ok_codes=(1,))
    assert any("unknown continents" in p for p in res["problems"])


def test_upsert_program_dedupes_by_school_program_track(state):
    again = json.loads((EX / "programs.json").read_text())[:1]
    again[0]["deadline"] = "2027-02-10"
    res = run(state, "upsert", "program", "--json", json.dumps(again))
    assert res["items"] == [{"id": "P001", "result": "updated"}]
    progs = json.loads((state / "programs.json").read_text())["programs"]
    assert len(progs) == 5
    assert progs[0]["deadline"] == "2027-02-10"
    assert progs[0]["sources"]  # merge kept the other fields


def test_rank_excludes_closed_and_orders_by_score(state):
    res = run(state, "rank")
    t2 = res["tracks"]["T2"]
    assert [x["id"] for x in t2["ranked"]] == ["P003"]
    assert t2["excluded"][0]["id"] == "P004"
    assert "closed" in t2["excluded"][0]["why"][0]
    t1 = res["tracks"]["T1"]
    scores = [x["score"] for x in t1["ranked"]]
    assert scores == sorted(scores, reverse=True)


def test_custom_weight_changes_ranking(state):
    # P001: better fit and reputation; P002: full funding. Funding-heavy weights favour P002,
    # fit-heavy weights favour P001.
    run(state, "profile", "--set", 'tracks=' + json.dumps([
        {"id": "T1", "level": "masters", "field": "Computer Science", "continents": ["Europe", "Asia"],
         "weights": {"fit": 5, "funding": 0, "cost": 0, "reputation": 1, "location": 1, "deadline": 0}},
        {"id": "T2", "level": "phd", "field": "Cyber Security", "continents": ["North America", "Europe"]},
        {"id": "T3", "level": "summer", "field": "Computer Science", "continents": ["Europe"]}]))
    res = run(state, "rank")
    assert res["tracks"]["T1"]["ranked"][0]["id"] == "P001"


def test_unknown_phd_funding_uses_regional_prior():
    track = {"level": "phd"}
    us = grad.funding_component({"funding": {"type": "unknown"}, "continent": "North America"}, track, [])[0]
    asia = grad.funding_component({"funding": {"type": "unknown"}, "continent": "Asia"}, track, [])[0]
    ms = grad.funding_component({"funding": {"type": "unknown"}, "continent": "North America"}, {"level": "masters"}, [])[0]
    assert us > asia > ms


def test_needs_full_funding_excludes_unfunded():
    p = {"id": "P1", "funding": {"type": "none"}, "deadline": "2027-03-01"}
    s = grad.score_program(p, {"level": "masters"}, {"constraints": {"needs_full_funding": True}}, [])
    assert s["excluded"]


def test_checklist_sync_is_idempotent(state):
    first = run(state, "checklist")
    second = run(state, "checklist")
    assert first["added"] and second["added"] == []
    items = json.loads((state / "programs.json").read_text())["checklist"]
    p3 = [c for c in items if c["program"] == "P003"]
    kinds = sorted(c["kind"] for c in p3)
    assert kinds.count("letter") == 3 and kinds.count("essay") == 2 and "fee" in kinds


def test_deadlines_groups_items_and_lists_closed(state):
    run(state, "checklist")
    run(state, "assign", "R1", "--to", "P003")
    res = run(state, "deadlines", "--within", "14")
    soon = {r["id"]: r for r in res["due_soon"]}
    assert soon["P003"]["open_items"] == 9
    assert [c["id"] for c in res["closed"]] == ["P004"]
    assert not any(r["id"].startswith("C") for r in res["overdue"])  # closed programme's items stay quiet
    assert any("not been asked" in w for w in res["warnings"])


def test_done_items_drop_out(state):
    run(state, "checklist")
    items = json.loads((state / "programs.json").read_text())["checklist"]
    cid = next(c["id"] for c in items if c["program"] == "P003" and c["kind"] == "fee")
    run(state, "set", cid, "--set", "status=done")
    res = run(state, "deadlines")
    p3 = next(r for r in res["due_soon"] if r["id"] == "P003")
    assert p3["open_items"] == 8


def test_validate_flags_stale_source_and_two_tracks(state):
    res = run(state, "validate")
    assert res["fix"] == []
    joined = " ".join(res["review"])
    assert "re-check" in joined and "more than one track" in joined


def test_validate_catches_bad_refs(state):
    run(state, "upsert", "check", "--json", '{"program": "P999", "item": "x"}', ok_codes=(1,))
    res = run(state, "validate", ok_codes=(1,))
    assert any("unknown P999" in f for f in res["fix"])


def test_story_selection_prefers_track_and_prompt(state):
    res = run(state, "stories", "--track", "T2", "--prompt-type", "sop")
    assert res["stories"][0]["id"] == "S02"
    res = run(state, "stories", "--track", "T1", "--prompt-type", "motivation-letter")
    assert res["stories"][0]["id"] == "S01"


def test_use_records_once(state):
    run(state, "use", "--stories", "S01", "--program", "P001", "--essay", "E1")
    run(state, "use", "--stories", "S01", "--program", "P001", "--essay", "E1")
    s = json.loads((state / "stories.json").read_text())["stories"][0]
    assert s["used_in"] == [{"program": "P001", "essay": "E1"}]


def test_essay_check(state, tmp_path):
    f = tmp_path / "e.md"
    f.write_text("Ever since I was a child I loved computers \u2014 and [SCHOOL] is great.\n\nI built a thing.")
    res = run(state, "essay-check", str(f), "--program", "P003", "--essay", "E1", ok_codes=(1,))
    assert res["limit"] == 1000
    assert any("\u2014" in x for x in res["fix"]) and any("[SCHOOL]" in x for x in res["fix"])
    assert any("Ever since I was a child" in x for x in res["fix"])
    f.write_text(" ".join(["word"] * 1001))
    res = run(state, "essay-check", str(f), "--limit", "1000", ok_codes=(1,))
    assert any("over the 1000 limit by 1" in x for x in res["fix"])


def test_pages_limit_is_not_counted_as_words(state, tmp_path):
    f = tmp_path / "e.md"
    f.write_text("A short letter.")
    res = run(state, "essay-check", str(f), "--program", "P004", "--essay", "E1")
    assert any("pages" in x for x in res["review"])


def test_render_builds_both_workbooks(state, tmp_path):
    from openpyxl import load_workbook
    run(state, "checklist")
    res = run(state, "render", "--out", str(tmp_path / "render"))
    dash = load_workbook(res["files"][0])
    assert dash.sheetnames == ["Overview", "Rank Masters - Computer Science", "Rank PhD - Cyber Security",
                               "Rank Summer Research - Computer", "Checklist", "Deadlines", "Scholarships", "Recommenders", "Sources", "Profile"]
    assert dash["Checklist"].max_row > 20
    bank = load_workbook(res["files"][1])
    assert bank["Stories"]["A2"].value == "S01"


def test_folder_name_is_drive_safe(state):
    res = run(state, "folder-name", "P003")
    assert res == {"ok": True, "parent": "4 PhD - Cyber Security", "name": "Westfield University - PhD Computer Science Security"}


def test_skill_copies_are_in_sync():
    r = subprocess.run([sys.executable, str(ROOT / "tools/sync_shared.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_every_skill_has_frontmatter():
    for skill in (ROOT / "skills").iterdir():
        text = (skill / "SKILL.md").read_text()
        assert text.startswith("---\nname: " + skill.name + "\n"), skill.name
        assert "description:" in text.split("---")[1]


def test_cliche_patterns_compile_and_have_fields():
    import re
    data = json.loads((ROOT / "shared/cliches.json").read_text())
    ids = [p["id"] for p in data["patterns"]]
    assert len(ids) == len(set(ids))
    for p in data["patterns"]:
        re.compile(p["regex"], re.IGNORECASE)
        assert p["severity"] in ("fix", "review") and p["why"] and p["instead"], p["id"]


def test_cliche_detector_finds_with_line_and_context(state, tmp_path):
    f = tmp_path / "c.md"
    f.write_text("Ever since I was a child I loved code.\n\nIn conclusion, it is a testament to grit.")
    res = run(state, "cliches", str(f), ok_codes=(1,))
    ids = {h["id"]: h for h in res["hits"]}
    assert {"open-childhood", "filler-conclusion", "ai-testament"} <= set(ids)
    assert ids["filler-conclusion"]["line"] == 3
    assert "In conclusion" in ids["filler-conclusion"]["quote"]


def test_cliche_detector_avoids_plain_uses(state, tmp_path):
    f = tmp_path / "c.md"
    f.write_text("I volunteered with a foster care charity. We tested 30 prompts and found 4 leaks.")
    res = run(state, "cliches", str(f))
    assert res["hits"] == []


def test_profile_can_allow_and_add_cliches(state, tmp_path):
    run(state, "profile", "--set", 'style.cliches_allow=["claim-passion"]',
        "--set", 'style.cliches_extra=[{"phrase": "synergize"}]')
    f = tmp_path / "c.md"
    f.write_text("My passion for systems grew. We had to synergize.")
    res = run(state, "cliches", str(f), ok_codes=(1,))
    assert [h["match"] for h in res["hits"]] == ["synergize"]


def test_essay_check_reports_cliches_for_the_critic(state, tmp_path):
    f = tmp_path / "e.md"
    f.write_text("I have always been fascinated by networks. I built a scanner.")
    res = run(state, "essay-check", str(f), "--limit", "1000")
    assert {h["id"] for h in res["cliches"]} == {"claim-always", "claim-fascinated"}
    assert any("critic" in r for r in res["review"])
    assert res["fix"] == []


# ---------------------------------------------------------------- summer programmes and eligibility

def test_summer_track_gets_its_folder(state):
    res = run(state, "layout")
    assert "4 Summer Research - Computer Science" in res["folders"]


def test_graduating_too_early_is_ineligible_and_excluded(state):
    res = run(state, "eligibility", "P005")["results"][0]
    assert res["overall"] == "no"
    assert "2028-01-01" in res["summary"]
    ranked = run(state, "rank")["tracks"]["T3"]
    assert ranked["ranked"] == [] and "not eligible" in ranked["excluded"][0]["why"][0]


def test_later_graduation_makes_it_eligible(state):
    run(state, "profile", "--set", "applicant.expected_graduation=2028-06")
    res = run(state, "eligibility", "P005")["results"][0]
    assert res["overall"] == "yes", res
    assert run(state, "rank")["tracks"]["T3"]["ranked"][0]["id"] == "P005"


def test_missing_fact_means_check_not_no(state):
    run(state, "profile", "--set", "applicant.study_start=null")
    run(state, "profile", "--set", "applicant.expected_graduation=2028-06")
    res = run(state, "eligibility", "P005")["results"][0]
    assert res["overall"] == "check" and "study_start" in res["summary"]
    v = run(state, "validate")
    assert any("eligibility unclear" in r and "P005" in r for r in v["review"])


@pytest.mark.parametrize("rule,app,expected", [
    ({"type": "min_gpa", "value": 3.0, "scale": 4.0}, {"gpa": 3.6, "gpa_scale": 4.0}, "met"),
    ({"type": "min_gpa", "value": 80, "scale": 100}, {"gpa": 3.0, "gpa_scale": 4.0}, "not_met"),
    ({"type": "nationality_in", "countries": ["Ghana", "Kenya"]}, {"nationality": "ghana"}, "met"),
    ({"type": "nationality_not_in", "countries": ["Ghana"]}, {"nationality": "Ghana"}, "not_met"),
    ({"type": "min_years_completed", "years": 2, "by": "2027-07", "masters_meet": True}, {"study_level": "master"}, "met"),
    ({"type": "min_years_completed", "years": 2, "by": "2027-07"}, {"study_start": "2026-09"}, "not_met"),
    ({"type": "graduation_by", "date": "2027-08-31"}, {"expected_graduation": "2027-05"}, "met"),
    ({"type": "enrolled"}, {}, "unknown"),
    ({"type": "manual", "status": "not_met"}, {}, "not_met"),
])
def test_rule_types(rule, app, expected):
    assert grad.check_rule(rule, app)[0] == expected


def test_unknown_rule_type_is_flagged(state):
    progs = json.loads((state / "programs.json").read_text())
    progs["programs"][0]["eligibility"] = [{"criterion": "x", "rule": {"type": "age_under"}}]
    (state / "programs.json").write_text(json.dumps(progs))
    res = run(state, "validate", ok_codes=(1,))
    assert any("age_under" in f for f in res["fix"])


# ---------------------------------------------------------------- CV, PDFs, scan, readiness

@pytest.fixture
def cv_state(state):
    import shutil
    shutil.copy(EX / "cv.json", state / "cv.json")
    run(state, "set", "P003", "--set", 'cv_focus=["security","ml","research"]', "--set", "status=shortlisted")
    return state


def test_cv_puts_research_first_for_phd(cv_state, tmp_path):
    res = run(cv_state, "cv", "P003", "--out", str(tmp_path))["cvs"][0]
    assert res["fits"] and res["pages"] <= 2
    md = Path(res["markdown"]).read_text()
    assert md.index("## Research experience") < md.index("## Experience")
    assert md.index("Research Assistant, LLM agent security") < md.index("Backend Engineering Intern")


def test_cv_europass_headings(cv_state, tmp_path):
    res = run(cv_state, "cv", "P005", "--out", str(tmp_path), "--format", "europass", "--max-pages", "1")["cvs"][0]
    md = Path(res["markdown"]).read_text()
    assert "## Education and training" in md and "## Digital skills" in md
    assert res["pages"] == 1


def test_cv_trims_content_to_fit_one_page(cv_state, tmp_path):
    cv = json.loads((cv_state / "cv.json").read_text())
    base = cv["experience"][0]
    cv["experience"] = [dict(base, id=f"X{i}", title=f"Role {i}", bullets=[f"Long bullet {i} " + "word " * 25] * 3) for i in range(12)]
    cv["projects"] = [dict(cv["projects"][0], id=f"J{i}", title=f"Project {i}") for i in range(8)]
    cv["awards"] = [{"title": f"Award {i}", "year": 2020 + i % 5} for i in range(12)]
    (cv_state / "cv.json").write_text(json.dumps(cv))
    res = run(cv_state, "cv", "P003", "--out", str(tmp_path), "--max-pages", "1")["cvs"][0]
    assert res["pages"] == 1 and res["fits"]
    assert res["trimmed"], "should report what it cut"


def test_cv_needs_cv_json(state, tmp_path):
    res = run(state, "cv", "P003", "--out", str(tmp_path), ok_codes=(2,))
    assert "cv.json" in res["error"]


def test_pdf_counts_pages_and_flags_overflow(tmp_path):
    f = tmp_path / "letter.md"
    f.write_text("\n\n".join(["This is a paragraph of a motivation letter. " * 12] * 3))
    ok = run(tmp_path, "pdf", str(f), "--out", str(tmp_path / "a.pdf"), "--max-pages", "1")
    assert ok["pages"] == 1
    f.write_text("\n\n".join(["This is a paragraph of a motivation letter. " * 12] * 12))
    over = run(tmp_path, "pdf", str(f), "--out", str(tmp_path / "b.pdf"), "--max-pages", "1", ok_codes=(1,))
    assert over["pages"] > 1 and "cut text" in over["fix"][0]


def test_scan_finds_new_and_changed_then_remembers(state):
    files = [{"id": "a", "title": "S01 Coding club", "modifiedTime": "2026-12-01T10:00:00Z", "folder": "1 Raw Stories"},
             {"id": "b", "title": "CV", "modifiedTime": "2026-12-02T10:00:00Z", "folder": "3 Documents"}]
    first = run(state, "scan", "--files", json.dumps(files), "--commit")
    assert {f["id"] for f in first["new"]} == {"a", "b"}
    files[1]["modifiedTime"] = "2026-12-14T09:00:00Z"
    files.append({"id": "c", "title": "Old essay", "modifiedTime": "2026-12-14T09:00:00Z", "folder": "2 Writing Samples"})
    second = run(state, "scan", "--files", json.dumps(files))
    assert [f["id"] for f in second["changed"]] == ["b"] and [f["id"] for f in second["new"]] == ["c"]
    assert second["new"][0]["folder"] == "samples" and second["unchanged"] == 1


def test_readiness_splits_what_needs_the_applicant(state):
    run(state, "set", "P003", "--set", "status=applying")
    run(state, "checklist", "--program", "P003")
    run(state, "doc", "transcript", "--file-id", "t1", "--title", "Transcript 2026")
    items = json.loads((state / "programs.json").read_text())["checklist"]
    essay = next(c for c in items if c["program"] == "P003" and c["kind"] == "essay")
    run(state, "set", essay["id"], "--set", "status=drafting")
    r = run(state, "readiness")["programmes"][0]
    assert r["id"] == "P003" and not r["complete"]
    assert any("Transcript" in x for x in r["ready_to_upload"])
    assert any("Statement of purpose" in x for x in r["drafts"])
    assert any("fee" in x.lower() for x in r["needs_you"])


def test_template_is_followed_exactly(cv_state, tmp_path):
    t = json.loads((EX / "cv-template.json").read_text())
    run(cv_state, "template", "--json", json.dumps(t))
    res = run(cv_state, "cv", "P003", "--out", str(tmp_path))["cvs"][0]
    assert res["format"] == "template" and res["fits"] and res["pages"] == 1
    md = Path(res["markdown"]).read_text()
    headings = [l[3:] for l in md.splitlines() if l.startswith("## ")]
    expected = [s["heading"] for s in t["sections"]]
    assert headings == [h for h in expected if h in headings]          # same order, exact wording
    assert headings[:3] == ["EDUCATION", "RESEARCH EXPERIENCE", "PROFESSIONAL EXPERIENCE"]
    assert "Research Assistant, LLM agent security | Example University (Jan 2026 - Present)" in md
    assert "Example University | BSc in Computer Science" in md


def test_bad_template_is_rejected(cv_state):
    bad = {"sections": [{"heading": "STUFF", "source": "hobbies"}], "entry": "{title} {salary}", "font": "Comic"}
    res = run(cv_state, "template", "--json", json.dumps(bad), ok_codes=(1,))
    joined = " ".join(res["problems"])
    assert "hobbies" in joined and "salary" in joined and "Comic" in joined


def test_template_wins_but_flags_required_format(cv_state, tmp_path):
    run(cv_state, "template", "--json", str(EX / "cv-template.json"))
    run(cv_state, "set", "P005", "--set", "cv_format=europass")
    res = run(cv_state, "cv", "P005", "--out", str(tmp_path))["cvs"][0]
    assert res["format"] == "template" and "europass" in res["note"]
    res = run(cv_state, "cv", "P005", "--out", str(tmp_path), "--format", "europass")["cvs"][0]
    assert res["format"] == "europass"


@pytest.mark.parametrize("raw,style,expected", [
    ("2023-08", "Mon YYYY", "Aug 2023"), ("2023-08", "MM/YYYY", "08/2023"), ("2023", "Mon YYYY", "2023"),
    ("present", "Mon YYYY", "Present"), ("2027-12 (expected)", "Mon YYYY", "Dec 2027 (expected)")])
def test_date_formats(raw, style, expected):
    assert grad.fmt_date(raw, style) == expected
