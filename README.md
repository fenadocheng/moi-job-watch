# 內政部職缺每日報表

每天從行政院人事行政總處「事求人機關徵才系統」Open Data 篩出內政部（含所屬）職缺，產生靜態 HTML 報表（GitHub Pages）。

- 條件：內政部（含所屬）、職系資訊處理／綜合行政、官等含薦任、須具公務人員任用資格、有效期內
- 另列：全國職缺中資格條件寫明可收資訊處理職系者
- 排序：台中以南＋資訊處理 → 資訊處理 → 台中以南 → 其他

```
python -m pip install -r requirements.txt
python -m pytest
python run.py   # 產出 docs/index.html
```

資料來源：事求人 Open Data（政府資料開放授權條款）。