"""解析事求人 Open Data XML，套用內政部職缺篩選規則。"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from urllib.parse import parse_qs, urlparse

TARGET_SYSNAMS = {"資訊處理", "綜合行政"}


@dataclass(frozen=True)
class Job:
    work_id: str
    org_id: str
    org_name: str
    title: str
    rank: str  # 職等文字，如「薦任第6職等至薦任第7職等」
    sysnam: str  # 職系
    type: str  # 官等，如「薦任,委任」
    work_type: str  # "1" = 須具公務人員任用資格
    number_of: str
    work_places: tuple[str, ...]  # 如 ("10-臺北市",)
    date_from: date | None
    date_to: date | None  # None = 徵到為止
    work_quality: str
    work_item: str
    work_address: str
    contact_method: str
    view_url: str


def roc_to_date(s: str) -> date | None:
    """民國 yyyMMdd → date；9991231 或空白視為無期限（None）。"""
    s = (s or "").strip()
    if not s or s.startswith("999"):
        return None
    return date(int(s[:-4]) + 1911, int(s[-4:-2]), int(s[-2:]))


def _work_id(row: ET.Element) -> str:
    url = row.findtext("VIEW_URL") or ""
    ids = parse_qs(urlparse(url).query).get("work_id")
    if ids:
        return ids[0]
    return "|".join(row.findtext(k) or "" for k in ("ORG_ID", "TITLE", "DATE_FROM", "DATE_TO"))


def parse_jobs(xml_bytes: bytes) -> tuple[str, list[Job]]:
    """回傳 (ANNOUNCE_DATE, 全部職缺)。"""
    root = ET.fromstring(xml_bytes)

    def t(row: ET.Element, key: str) -> str:
        return (row.findtext(key) or "").strip()

    jobs = [
        Job(
            work_id=_work_id(row),
            org_id=t(row, "ORG_ID"),
            org_name=t(row, "ORG_NAME"),
            title=t(row, "TITLE"),
            rank=t(row, "RANK"),
            sysnam=t(row, "SYSNAM"),
            type=t(row, "TYPE"),
            work_type=t(row, "Work_Type"),
            number_of=t(row, "NUMBER_OF"),
            work_places=tuple(p for p in t(row, "WORK_PLACE_TYPE").split(",") if p),
            date_from=roc_to_date(t(row, "DATE_FROM")),
            date_to=roc_to_date(t(row, "DATE_TO")),
            work_quality=t(row, "WORK_QUALITY"),
            work_item=t(row, "WORK_ITEM"),
            work_address=t(row, "WORK_ADDRESS"),
            contact_method=t(row, "CONTACT_METHOD"),
            view_url=t(row, "VIEW_URL"),
        )
        for row in root.findall("ROW")
    ]
    return (root.findtext("ANNOUNCE_DATE") or "").strip(), jobs


def is_moi(job: Job) -> bool:
    """內政部及所屬機關。"""
    return job.org_id.startswith("A01") or "內政部" in job.org_name or job.org_name == "中央警察大學"


def is_target(job: Job, today: date) -> bool:
    return (
        is_moi(job)
        and job.work_type == "1"
        and "薦任" in job.type
        and job.sysnam in TARGET_SYSNAMS
        and (job.date_from is None or job.date_from <= today)
        and (job.date_to is None or today <= job.date_to)
    )


def filter_jobs(jobs: list[Job], today: date) -> list[Job]:
    return [j for j in jobs if is_target(j, today)]


# 資格條件寫明「資訊處理…職系」（同一子句內），排除「資訊處理能力」這類敘述
IT_ELIGIBLE_RE = re.compile(r"資訊處理[^，,。；;\n]{0,15}職系")


def is_it_eligible(job: Job, today: date) -> bool:
    """全國職缺中，職系不是資訊處理、但資格條件寫明資訊處理職系可應徵者。"""
    return (
        job.sysnam != "資訊處理"
        and job.work_type == "1"
        and "薦任" in job.type
        and (job.date_from is None or job.date_from <= today)
        and (job.date_to is None or today <= job.date_to)
        and IT_ELIGIBLE_RE.search(job.work_quality) is not None
        and not is_target(job, today)
    )


def filter_it_eligible(jobs: list[Job], today: date) -> list[Job]:
    return [j for j in jobs if is_it_eligible(j, today)]
