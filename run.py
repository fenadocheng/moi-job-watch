"""每日執行：下載 → 篩選 → 產出 docs/index.html、更新 data/seen.json。"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jobwatch.fetch import fetch_xml
from jobwatch.filter import filter_it_eligible, filter_jobs, parse_jobs
from jobwatch.report import render_html, update_seen

ROOT = Path(__file__).parent
SEEN_PATH = ROOT / "data" / "seen.json"
OUT_PATH = ROOT / "docs" / "index.html"
TAIPEI = timezone(timedelta(hours=8))  # 台灣無日光節約時間


def main() -> int:
    today = datetime.now(TAIPEI).date()
    announce, jobs = parse_jobs(fetch_xml())
    main_jobs = filter_jobs(jobs, today)
    extra = filter_it_eligible(jobs, today)

    seen = json.loads(SEEN_PATH.read_text(encoding="utf-8")) if SEEN_PATH.exists() else {}
    seen, new_ids = update_seen(seen, main_jobs + extra, today)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_html(main_jobs, extra, new_ids, today, announce), encoding="utf-8")
    SEEN_PATH.write_text(json.dumps(seen, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"{today} 全部 {len(jobs)} 筆；內政部 {len(main_jobs)} 筆；跨職系 {len(extra)} 筆；新增 {len(new_ids)} 筆")
    return 0


if __name__ == "__main__":
    sys.exit(main())
