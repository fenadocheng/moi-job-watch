from dataclasses import replace
from datetime import date
from pathlib import Path

from jobwatch.filter import filter_jobs, parse_jobs
from jobwatch.report import is_south, priority, render_html, sort_jobs, update_seen

FIXTURE = Path(__file__).parent / "fixtures" / "sample.xml"
TODAY = date(2026, 12, 4)


def hits():
    _, jobs = parse_jobs(FIXTURE.read_bytes())
    return filter_jobs(jobs, TODAY)


def test_is_south_with_multiple_places():
    j = hits()[0]
    assert is_south(replace(j, work_places=("10-臺北市", "82-高雄市")))
    assert is_south(replace(j, work_places=("42-臺中市",)))
    assert not is_south(replace(j, work_places=("10-臺北市", "97-花蓮縣")))


def test_priority_order():
    j = hits()[0]
    south_it = replace(j, sysnam="資訊處理", work_places=("72-臺南市",))
    it = replace(j, sysnam="資訊處理", work_places=("10-臺北市",))
    south = replace(j, sysnam="綜合行政", work_places=("54-南投縣",))
    other = replace(j, sysnam="綜合行政", work_places=("10-臺北市",))
    assert [priority(x) for x in (south_it, it, south, other)] == [0, 1, 2, 3]


def test_sort_by_priority_then_deadline():
    j = hits()[0]
    a = replace(j, work_id="a", sysnam="綜合行政", work_places=("10-臺北市",), date_to=date(2026, 12, 5))
    b = replace(j, work_id="b", sysnam="資訊處理", work_places=("10-臺北市",), date_to=date(2026, 12, 30))
    c = replace(j, work_id="c", sysnam="資訊處理", work_places=("10-臺北市",), date_to=date(2026, 12, 10))
    d = replace(j, work_id="d", sysnam="資訊處理", work_places=("10-臺北市",), date_to=None)
    assert [x.work_id for x in sort_jobs([a, b, c, d])] == ["c", "b", "d", "a"]


def test_first_run_marks_nothing_new():
    jobs = hits()
    seen, new = update_seen({}, jobs, TODAY)
    assert new == set()
    assert seen["created"] == "2026-12-04"
    assert set(seen["jobs"]) == {j.work_id for j in jobs}


def test_new_job_detected_and_stays_new_same_day():
    jobs = hits()
    seen, _ = update_seen({}, jobs[:-1], date(2026, 12, 3))
    seen, new = update_seen(seen, jobs, TODAY)
    assert new == {jobs[-1].work_id}
    seen, new_again = update_seen(seen, jobs, TODAY)  # 同日重跑
    assert new_again == {jobs[-1].work_id}
    _, next_day = update_seen(seen, jobs, date(2026, 12, 5))
    assert next_day == set()


def test_render_html_contents():
    jobs = hits()
    new = {jobs[0].work_id}
    page = render_html(jobs, [], new, TODAY, "1151204")
    assert "<title>內政部職缺每日報表</title>" in page
    assert "職缺總表" in page and "今日新增 1 筆" in page
    # 每筆職缺是一個可展開的列：summary 為總表欄位，明細在展開後
    assert page.count('<details class="job') == len(jobs)
    assert all(j.view_url in page for j in jobs)
    assert "ecpa.dgpa.gov.tw" in page


def test_render_escapes_html():
    j = replace(hits()[0], title="<script>x</script>")
    page = render_html([j], [], set(), TODAY, "1151204")
    assert "<script>x</script>" not in page


def test_render_empty_new_section():
    page = render_html(hits(), [], set(), TODAY, "1151204")
    assert "今日無新增職缺" in page


def test_render_it_eligible_section():
    j = replace(hits()[0], work_id="x1", org_name="勞動部勞工保險局", sysnam="社勞行政",
                view_url="https://example/x1")
    page = render_html(hits(), [j], set(), TODAY, "1151204")
    assert "資格可收資訊處理職系" in page
    assert "勞動部勞工保險局" in page and "https://example/x1" in page
    empty = render_html(hits(), [], set(), TODAY, "1151204")
    assert "目前無" in empty