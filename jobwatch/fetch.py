"""下載事求人 Open Data XML（ASP.NET postback）。"""
from __future__ import annotations

import html
import re
import time

import requests

OPENDATA_URL = "https://web3.dgpa.gov.tw/want03front/AP/WANTF00003.aspx"
DOWNLOAD_BUTTON = "ctl00$ContentPlaceHolder1$btn_DownloadXML"
HIDDEN_RE = re.compile(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"')
HEADERS = {"User-Agent": "Mozilla/5.0 (job-watch daily report)"}


def fetch_xml(retries: int = 3, timeout: int = 60) -> bytes:
    last: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            s = requests.Session()
            s.headers.update(HEADERS)
            page = s.get(OPENDATA_URL, timeout=timeout)
            page.raise_for_status()
            form = {k: html.unescape(v) for k, v in HIDDEN_RE.findall(page.text)}
            if "__VIEWSTATE" not in form:
                raise RuntimeError("Open Data 頁面找不到 __VIEWSTATE，網站可能改版")
            form[DOWNLOAD_BUTTON] = "職缺 Open Data(XML)"
            r = s.post(OPENDATA_URL, data=form, timeout=timeout)
            r.raise_for_status()
            if not r.content.lstrip().startswith(b"<?xml") or b"<ROW>" not in r.content:
                raise RuntimeError("下載內容不是職缺 XML，網站可能改版")
            return r.content
        except Exception as exc:  # noqa: BLE001 — 重試後再拋出
            last = exc
            if attempt < retries:
                time.sleep(10 * attempt)
    raise RuntimeError(f"下載 Open Data 失敗（已重試 {retries} 次）：{last}") from last
