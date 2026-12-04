from datetime import date
from pathlib import Path

from jobwatch.filter import filter_jobs, is_target, parse_jobs, roc_to_date

FIXTURE = Path(__file__).parent / "fixtures" / "sample.xml"
TODAY = date(2026, 12, 4)


def load():
    return parse_jobs(FIXTURE.read_bytes())


def test_roc_to_date():
    assert roc_to_date("1151204") == date(2026, 12, 4)
    assert roc_to_date("1130306") == date(2024, 3, 6)
    assert roc_to_date("9991231") is None  # 徵到為止
    assert roc_to_date("") is None


def test_parse_announce_and_work_id():
    announce, jobs = load()
    assert announce == "1151204"
    assert all(j.work_id for j in jobs)
    assert len({j.work_id for j in jobs}) == len(jobs)


def test_filter_matches_site_query_on_2026_12_04():
    _, jobs = load()
    hits = filter_jobs(jobs, TODAY)
    got = sorted((j.org_name, j.title, j.sysnam) for j in hits)
    assert got == sorted([
        ("內政部", "設計師", "資訊處理"),
        ("內政部", "科員", "綜合行政"),
        ("內政部", "科員", "綜合行政"),
        ("內政部", "科員", "綜合行政"),
        ("內政部土地重劃工程處", "科員", "綜合行政"),
        ("內政部國家公園署", "專員", "綜合行政"),
    ])


def test_identical_rows_kept_separately():
    _, jobs = load()
    clerks = [j for j in filter_jobs(jobs, TODAY) if j.org_name == "內政部" and j.title == "科員"]
    assert len({j.work_id for j in clerks}) == 3


def test_excludes_non_moi_and_committee_only():
    _, jobs = load()
    hits = filter_jobs(jobs, TODAY)
    assert all(j.org_id.startswith("A01") or "內政部" in j.org_name for j in hits)
    # 陽明山辦事員為「委任」→ 排除
    assert not any(j.title == "辦事員" for j in hits)


def test_validity_window():
    _, jobs = load()
    job = next(j for j in filter_jobs(jobs, TODAY) if j.org_name == "內政部國家公園署")
    assert job.date_from == date(2026, 12, 3)
    assert not is_target(job, date(2026, 12, 2))  # 尚未開始
    assert is_target(job, job.date_to)  # 迄日當天仍有效
    assert not is_target(job, date(2026, 12, 16))  # 已過期


def test_it_eligible_requires_sysnam_wording():
    from dataclasses import replace
    from jobwatch.filter import is_it_eligible
    base = filter_jobs(load()[1], TODAY)[0]
    other = replace(base, org_id="X", org_name="勞動部勞工保險局", sysnam="社勞行政")
    yes = replace(other, work_quality="具社勞行政或資訊處理職系薦任第六職等任用資格者。")
    yes2 = replace(other, work_quality="具資訊處理、綜合行政職系任用資格")
    no = replace(other, work_quality="具電腦操作與資訊處理能力。")
    assert is_it_eligible(yes, TODAY)
    assert is_it_eligible(yes2, TODAY)
    assert not is_it_eligible(no, TODAY)
    # 職系本身就是資訊處理、或委任、或已在內政部清單者，不重複列入
    assert not is_it_eligible(replace(yes, sysnam="資訊處理"), TODAY)
    assert not is_it_eligible(replace(yes, type="委任"), TODAY)
    moi = replace(base, sysnam="綜合行政", work_quality="具綜合行政或資訊處理職系任用資格")
    assert not is_it_eligible(moi, TODAY)


def test_real_data_has_no_false_positive_ability_wording():
    from jobwatch.filter import filter_it_eligible
    _, jobs = load()
    # 2026-12-04 實際資料中提到「資訊處理」的都是「資訊處理能力」，不應列入
    assert any("資訊處理能力" in j.work_quality for j in jobs)
    assert filter_it_eligible(jobs, TODAY) == []


def test_police_university_counts_as_moi():
    from dataclasses import replace
    _, jobs = load()
    base = filter_jobs(jobs, TODAY)[0]
    cpu = replace(base, org_id="301210000T", org_name="中央警察大學")
    assert is_target(cpu, TODAY)
    other = replace(base, org_id="376480303I", org_name="南投縣政府")
    assert not is_target(other, TODAY)
