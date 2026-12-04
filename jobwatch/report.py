"""新增判斷、優先排序與 HTML 報表產出。"""
from __future__ import annotations

from datetime import date
from html import escape

from jobwatch.filter import Job

# 台中以南（西部）：臺中、彰化、南投、雲林、嘉義市、嘉義縣、臺南、高雄、屏東
SOUTH_CODES = {"42", "50", "54", "63", "60", "61", "72", "82", "90"}
CLOSING_DAYS = 7

SEARCH_URL = "https://web3.dgpa.gov.tw/want03front/AP/WANTF00001.aspx"
APPLY_ECPA_URL = "https://ecpa.dgpa.gov.tw/uIAM/clogin.asp?returnUrl=https://web3.dgpa.gov.tw/want03resume/sso_verify.aspx"
APPLY_NON_URL = "https://web3.dgpa.gov.tw/WANT03RESUME_N/WANTLogin.aspx"


def is_south(job: Job) -> bool:
    return any(p.split("-", 1)[0] in SOUTH_CODES for p in job.work_places)


def is_it(job: Job) -> bool:
    return job.sysnam == "資訊處理"


def priority(job: Job) -> int:
    """0=台中以南＋資訊處理，1=資訊處理，2=台中以南，3=其他。"""
    if is_it(job):
        return 0 if is_south(job) else 1
    return 2 if is_south(job) else 3


def sort_jobs(jobs: list[Job]) -> list[Job]:
    return sorted(jobs, key=lambda j: (priority(j), j.date_to or date.max, j.org_name, j.title))


def days_left(job: Job, today: date) -> int | None:
    return None if job.date_to is None else (job.date_to - today).days


def update_seen(seen: dict, jobs: list[Job], today: date) -> tuple[dict, set[str]]:
    """記錄每個 work_id 首次出現日期；回傳 (新 seen, 今日新增 id)。首次建檔當天不算新增。"""
    today_s = today.isoformat()
    created = seen.get("created", today_s)
    first_seen: dict[str, str] = dict(seen.get("jobs", {}))
    for j in jobs:
        first_seen.setdefault(j.work_id, today_s)
    new = set() if created == today_s else {j.work_id for j in jobs if first_seen[j.work_id] == today_s}
    return {"created": created, "jobs": first_seen}, new


# ---------- HTML ----------
# ---------- HTML ----------

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1f2933;--mute:#616e7c;--line:#e4e7eb;--accent:#0b6e4f;--it:#7a4cc2;--south:#c25e00;--warn:#c62828}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Noto Sans TC","Microsoft JhengHei",sans-serif}
main{max-width:960px;margin:0 auto;padding:16px}
header h1{font-size:1.4rem;margin:.2em 0}.meta{color:var(--mute);font-size:.88rem}
.stats{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:6px 14px}
.stat b{font-size:1.25rem;margin-right:4px}
.links a{display:inline-block;margin:4px 8px 4px 0;padding:6px 12px;border-radius:8px;background:var(--accent);color:#fff;text-decoration:none;font-size:.88rem}
.links a.alt{background:#52606d}
h2{font-size:1.12rem;margin:26px 0 6px}
.empty{color:var(--mute);padding:8px 0}.note{color:var(--mute);font-size:.88rem;margin:4px 0}
.tbl{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.hd,.job>summary{display:grid;grid-template-columns:2.2fr 1fr 1.6fr .9fr 1fr;gap:8px;align-items:center;padding:8px 12px}
.hd{background:#eef1f4;color:var(--mute);font-size:.82rem;font-weight:600}
.job{border-top:1px solid var(--line)}.job>summary{cursor:pointer;list-style:none}.job>summary::-webkit-details-marker{display:none}
.job>summary:hover{background:#f9fafb}.job[open]>summary{background:#f1f8f5}
.job.p0>summary,.job.p1>summary{box-shadow:inset 4px 0 var(--it)}.job.p2>summary{box-shadow:inset 4px 0 var(--south)}
.ttl b{font-size:1rem}.ttl small{display:block;color:var(--mute)}.m-only{display:none}.c-sm{font-size:.86rem}
.tags span{display:inline-block;font-size:.72rem;padding:0 7px;border-radius:999px;margin:1px 3px 1px 0;color:#fff;white-space:nowrap}
.t-it{background:var(--it)}.t-south{background:var(--south)}.t-new{background:var(--accent)}.t-close{background:var(--warn)}.t-x{background:#52606d}
.left.warn{color:var(--warn);font-weight:700}
.body{padding:4px 16px 14px;background:#fbfcfd;border-top:1px dashed var(--line)}
dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:8px 0;font-size:.9rem}dt{color:var(--mute)}dd{margin:0}
.sec{margin-top:10px;font-size:.88rem}.sec h4{margin:0;font-size:.9rem;color:var(--accent)}.sec p{white-space:pre-wrap;margin:4px 0 0}
.btn{display:inline-block;margin-top:8px;padding:6px 12px;border-radius:8px;border:1px solid var(--accent);color:var(--accent);text-decoration:none;font-size:.88rem}
footer{color:var(--mute);font-size:.8rem;margin:28px 0 16px}
@media (max-width:640px){.hd{display:none}.job>summary{grid-template-columns:1fr auto;gap:2px 8px}
.c-sys,.c-rank,.c-place{display:none}.m-only{display:inline}.c-left{text-align:right}}
"""


def _roc(d: date | None) -> str:
    return "徵到為止" if d is None else f"{d.year - 1911}/{d.month:02d}/{d.day:02d}"


def _row(job: Job, today: date, new_ids: set[str], cross: bool) -> str:
    """總表一列（summary），點開顯示明細。"""
    e = escape
    left = days_left(job, today)
    tags = []
    if job.work_id in new_ids:
        tags.append('<span class="t-new">新</span>')
    if is_it(job):
        tags.append('<span class="t-it">⭐ 資訊</span>')
    if is_south(job):
        tags.append('<span class="t-south">📍 中南部</span>')
    if cross:
        tags.append('<span class="t-x">跨職系</span>')
    places = "、".join(p.split("-", 1)[-1] for p in job.work_places) or "—"
    closing = left is not None and left <= CLOSING_DAYS
    left_s = "徵到為止" if left is None else f"剩 {left} 天"
    texts = "".join(
        f'<div class="sec"><h4>{label}</h4><p>{e(text)}</p></div>'
        for label, text in (("資格條件", job.work_quality), ("工作項目", job.work_item),
                            ("工作地址", job.work_address), ("報名方式", job.contact_method))
        if text
    )
    return f"""<details class="job p{priority(job)}"><summary>
<div class="ttl"><b>{e(job.title)}</b> <span class="tags">{''.join(tags)}</span><small>{e(job.org_name)}<span class="m-only">・{e(places)}</span></small></div>
<div class="c-sys c-sm">{e(job.sysnam)}</div><div class="c-rank c-sm">{e(job.rank)}</div>
<div class="c-place c-sm">{e(places)}</div><div class="c-left c-sm left{' warn' if closing else ''}">{left_s}<br><small>{_roc(job.date_to)}</small></div>
</summary><div class="body">
<dl><dt>職系</dt><dd>{e(job.sysnam)}</dd><dt>職等</dt><dd>{e(job.rank)}</dd>
<dt>名額</dt><dd>{e(job.number_of)}</dd><dt>地點</dt><dd>{e(places)}</dd>
<dt>公告期間</dt><dd>{_roc(job.date_from)} ～ {_roc(job.date_to)}</dd></dl>
{texts}
<a class="btn" href="{e(job.view_url)}" target="_blank" rel="noopener">職缺詳細／我要應徵 ↗</a>
</div></details>"""


def _table(title: str, jobs: list[Job], today: date, new_ids: set[str], empty: str, cross: bool) -> str:
    head = f"<h2>{title}（{len(jobs)}）</h2>"
    if not jobs:
        return head + f'<p class="empty">{empty}</p>'
    rows = "".join(_row(j, today, new_ids, cross) for j in sort_jobs(jobs))
    return (head + '<div class="tbl"><div class="hd"><div>職稱／機關</div><div>職系</div><div>職等</div>'
            f'<div>地點</div><div>截止</div></div>{rows}</div>')


def render_html(main: list[Job], extra: list[Job], new_ids: set[str], today: date,
                announce_date: str) -> str:
    """main：內政部清單；extra：全國資格可收資訊處理職系者。總表為主，點列展開明細。"""
    all_jobs = main + extra
    n_new = sum(j.work_id in new_ids for j in all_jobs)
    n_close = sum((d := days_left(j, today)) is not None and d <= CLOSING_DAYS for j in all_jobs)
    announce = f"{announce_date[:-4]}/{announce_date[-4:-2]}/{announce_date[-2:]}" if len(announce_date) >= 7 else "—"
    new_note = f"今日新增 {n_new} 筆（標示「新」）" if n_new else "今日無新增職缺"
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>內政部職缺每日報表</title><style>{CSS}</style></head>
<body><main>
<header><h1>內政部職缺每日報表</h1>
<div class="meta">報表日期 {_roc(today)}｜資料更新 {announce}</div>
<div class="meta">條件：內政部（含所屬）・資訊處理／綜合行政・官等含薦任・須具公務人員任用資格・有效期內</div>
<div class="stats"><div class="stat"><b>{len(main)}</b>內政部職缺</div><div class="stat"><b>{n_new}</b>今日新增</div>
<div class="stat"><b>{n_close}</b>{CLOSING_DAYS} 天內截止</div><div class="stat"><b>{len(extra)}</b>跨職系可應徵</div></div>
<div class="links"><a href="{APPLY_ECPA_URL}" target="_blank" rel="noopener">現職公務人員應徵入口（eCPA）</a>
<a class="alt" href="{APPLY_NON_URL}" target="_blank" rel="noopener">非現職應徵入口</a>
<a class="alt" href="{SEARCH_URL}" target="_blank" rel="noopener">事求人查詢頁</a></div>
</header>
<p class="note">{new_note}。點選任一列可展開明細與應徵連結。</p>
{_table("職缺總表：內政部（含所屬）", main, today, new_ids, "目前無符合條件職缺", False)}
{_table("其他機關：資格可收資訊處理職系", extra, today, new_ids, "目前無", True)}
<footer>資料來源：行政院人事行政總處事求人機關徵才系統 Open Data（每 12 小時更新，當天新上架職缺最晚約半天後出現）。
排序：台中以南＋資訊處理 → 資訊處理 → 台中以南 → 其他，同級依截止日；紅字為 {CLOSING_DAYS} 天內截止。「跨職系」依資格條件文字比對，請以職缺詳細頁為準。</footer>
</main></body></html>
"""