# -*- coding: utf-8 -*-
"""
04-dashboard 数据构建脚本（成员 D）
读取上游 A（清洗结果）、C（规律验证结论），生成看板所需的结构化数据。

输入：
  ../01-cleaning/results/cleaned.csv       A 的清洗产物（5853 条，含 is_outlier 标记）
  ../01-cleaning/results/log.json          A 的清洗日志（六类问题计数、前后行数）
  ../03-validation/output/hypothesis.json  C 的规律验证结果（用于结论区引用）
  ../03-validation/output/analysis.json    C 的统计分析结果（用于口径一致性核对）
  ../data/raw/10_快递费用统计系统.csv        原始数据（仅在缺少 A 的产物时兜底重算）

输出：
  data/dashboard-data.js   前端渲染数据包
  data/stat_result.json    全量统计结果
  data/clean_meta.json     清洗元信息
  data/conclusion.json     结论与局限
"""
import json
import os
import re

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BASE)
OUT = os.path.join(BASE, "data")
os.makedirs(OUT, exist_ok=True)

CLEANED = os.path.join(REPO, "01-cleaning", "results", "cleaned.csv")
CLEAN_LOG = os.path.join(REPO, "01-cleaning", "results", "log.json")
HYPOTHESIS = os.path.join(REPO, "03-validation", "output", "hypothesis.json")
ANALYSIS_C = os.path.join(REPO, "03-validation", "output", "analysis.json")
RAW = os.path.join(REPO, "data", "raw", "10_快递费用统计系统.csv")
RAW_FALLBACK = os.path.join(BASE, "data", "raw", "10_快递费用统计系统.csv")


def load_clean():
    """优先使用 A 的清洗产物；缺失时按同一规则从原始 CSV 重建。"""
    if os.path.exists(CLEANED):
        d = pd.read_csv(CLEANED, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        n_raw = None
        if os.path.exists(CLEAN_LOG):
            n_raw = int(json.load(open(CLEAN_LOG, encoding="utf-8"))["raw_rows"])
        return d, n_raw, "01-cleaning/results/cleaned.csv"

    src = RAW if os.path.exists(RAW) else RAW_FALLBACK
    raw = pd.read_csv(src, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    n_raw = len(raw)
    d = raw.drop_duplicates().copy()
    d["date"] = d["date"].str.strip().str.replace("/", "-", regex=False)
    d = d[d["date"].str.match(r"^\d{4}-\d{1,2}-\d{1,2}$")]
    d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")

    def norm_company(s):
        s = s.replace("\u3000", "").replace(" ", "").strip()
        s = re.sub(r"(状态|公司|快递公司)$", "", s)
        return s or None

    d["company"] = d["company"].map(norm_company)

    def norm_amount(s):
        s = re.sub(r"[（(].*?[)）]", "", str(s)).replace(",", "").replace("，", "").replace("元", "")
        try:
            return float(s)
        except Exception:
            return np.nan

    d["amount"] = d["amount"].map(norm_amount)
    d["type"] = d["type"].str.strip()
    d = d[d["company"].notna() & d["amount"].notna() & d["type"].isin(["寄件", "收件"])]
    d = d[d["amount"] > 0]
    d["is_outlier"] = ((d["amount"] > 150)).astype(int)
    return d, n_raw, "data/raw/10_快递费用统计系统.csv（脚本重算）"


d, n_raw, src_name = load_clean()
n_clean = len(d)
d["amount"] = pd.to_numeric(d["amount"], errors="coerce")
if "is_outlier" in d.columns:
    d["is_outlier"] = pd.to_numeric(d["is_outlier"], errors="coerce").fillna(0).astype(int)
else:
    d["is_outlier"] = 0
d = d[d["amount"].notna()]
n_outlier = int((d["is_outlier"] == 1).sum())

# 分析样本：按组长定稿口径，A 清洗后的 5853 条 keep 全部纳入统计；
# 上游标记的 33 条 350 元高额记录保留在样本中并在明细里单独标记，不从主看板剔除。
a = d.copy()
a["month"] = a["date"].str[:7]

amount = a["amount"]
kpi = {
    "count": int(len(a)),
    "sum": round(float(amount.sum()), 2),
    "mean": round(float(amount.mean()), 2),
    "median": round(float(amount.median()), 2),
    "max": round(float(amount.max()), 2),
    "min": round(float(amount.min()), 2),
    "q1": round(float(amount.quantile(0.25)), 2),
    "q3": round(float(amount.quantile(0.75)), 2),
    "std": round(float(amount.std()), 2),
}

by_company = []
for c, g in a.groupby("company"):
    v = g["amount"]
    by_company.append({
        "company": c, "count": int(len(g)),
        "share": round(len(g) / len(a) * 100, 2),
        "sum": round(float(v.sum()), 2),
        "mean": round(float(v.mean()), 2),
        "median": round(float(v.median()), 2),
        "max": round(float(v.max()), 2),
        "min": round(float(v.min()), 2),
    })
by_company.sort(key=lambda x: -x["count"])

by_month = []
for m, g in a.groupby("month"):
    by_month.append({"month": m, "count": int(len(g)),
                     "sum": round(float(g["amount"].sum()), 2),
                     "mean": round(float(g["amount"].mean()), 2)})
by_month.sort(key=lambda x: x["month"])

by_type = []
for t, g in a.groupby("type"):
    by_type.append({"type": t, "count": int(len(g)),
                    "sum": round(float(g["amount"].sum()), 2),
                    "mean": round(float(g["amount"].mean()), 2)})

cross = {}
for c, g in a.groupby("company"):
    cross[c] = {m: int(v) for m, v in g.groupby("month").size().items()}

cs = sorted(by_company, key=lambda x: -x["median"])
gap = {"high": cs[0], "low": cs[-1], "diff": round(cs[0]["median"] - cs[-1]["median"], 2)}

ms = sorted(by_month, key=lambda x: -x["count"])
peak, low = ms[0], ms[-1]

hyp, c_scope = {}, {}
if os.path.exists(HYPOTHESIS):
    hyp = json.load(open(HYPOTHESIS, encoding="utf-8"))
if os.path.exists(ANALYSIS_C):
    c_scope = json.load(open(ANALYSIS_C, encoding="utf-8")).get("scope", {})
rule1 = hyp.get("rule1", {})
rule2 = hyp.get("rule2", {})

anomaly = {"count": n_outlier, "rawCount": n_raw,
           "rate": round(n_outlier / n_raw * 100, 2) if n_raw else 0}

stat = {
    "scope": {"rawRows": n_raw, "cleanedRows": n_clean, "analysisRows": int(len(a)),
              "outlierRows": n_outlier, "dateStart": a["date"].min(), "dateEnd": a["date"].max(),
              "months": int(a["month"].nunique()), "companies": int(a["company"].nunique()),
              "source": src_name},
    "kpi": kpi, "byCompany": by_company, "byMonth": by_month, "byType": by_type,
    "crossCompanyMonth": cross, "companyMedianGap": gap,
    "peakMonth": peak, "lowMonth": low,
    "anomaly": anomaly,
    "upstreamC": {
        "totalRows": c_scope.get("clean_rows"),
        "rule1": {k: rule1.get(k) for k in
                  ("pair_a", "pair_b", "mean_a", "mean_b", "mean_diff", "p", "significant", "conclusion_tag")},
        "rule2": {k: rule2.get(k) for k in
                  ("peak_month", "peak_count", "low_month", "low_count", "cv_count")},
    },
}
json.dump(stat, open(os.path.join(OUT, "stat_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

clean_meta = {"rawCount": n_raw, "cleanedCount": n_clean, "analysisCount": int(len(a)),
              "outlierCount": n_outlier, "source": src_name}
if os.path.exists(CLEAN_LOG):
    lg = json.load(open(CLEAN_LOG, encoding="utf-8"))
    clean_meta["counts"] = lg.get("counts")
    clean_meta["rejected"] = lg.get("rejected_reasons")
    clean_meta["distinctBeforeAfter"] = lg.get("distinct_before_after")
    clean_meta["comparison"] = lg.get("comparison")
json.dump(clean_meta, open(os.path.join(OUT, "clean_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

conclusion = {
    "limitation": ("数据为课程发放的模拟数据，覆盖 %s 至 %s 共 %d 个月；样本仅代表单一学生群体的寄收行为，"
                   "不能外推到全社会快递消费。上游 A 标记的 %d 条 350 元高额记录已保留在统计中并在明细里单独标注，"
                   "未从主看板剔除。所有结论均为样本内的描述性统计与相关现象，不构成因果推断。") % (
                      a["date"].min(), a["date"].max(), a["month"].nunique(), n_outlier),
    "items": [
        {"title": "公司差异", "text": "记录数最多的是 %s（%d 条，占 %.1f%%）；费用中位数最高的是 %s（%.2f 元），最低的是 %s（%.2f 元），差距仅 %.2f 元。" % (
            by_company[0]["company"], by_company[0]["count"], by_company[0]["share"],
            gap["high"]["company"], gap["high"]["median"],
            gap["low"]["company"], gap["low"]["median"], gap["diff"])},
    ],
}
json.dump(conclusion, open(os.path.join(OUT, "conclusion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

companies = sorted(a["company"].unique().tolist())
types = sorted(a["type"].unique().tolist())
months = sorted(a["month"].unique().tolist())
ci = {c: i for i, c in enumerate(companies)}
ti = {t: i for i, t in enumerate(types)}
mi = {m: i for i, m in enumerate(months)}
records = [[mi[m], ci[c], ti[t], round(float(x), 2), int(o)]
           for m, c, t, x, o in zip(a["month"], a["company"], a["type"], a["amount"], a["is_outlier"])]

payload = {
    "meta": {"rawCount": n_raw, "cleanedCount": n_clean, "analysisCount": int(len(a)),
             "outlierCount": n_outlier, "dateRange": [a["date"].min(), a["date"].max()],
             "source": "A 清洗结果 01-cleaning/results/cleaned.csv"},
    "dict": {"companies": companies, "types": types, "months": months},
    "records": records,
    "cleanMeta": clean_meta,
    "conclusion": conclusion,
    "upstreamC": stat["upstreamC"],
    "anomaly": anomaly,
}
with open(os.path.join(OUT, "dashboard-data.js"), "w", encoding="utf-8") as f:
    f.write("window.DASHBOARD_DATA = ")
    json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";\n")

print("原始", n_raw, "| A清洗后", n_clean, "| 异常标记", n_outlier, "| 分析样本", len(a))
print("KPI", kpi)
print("中位数差距", gap["high"]["company"], gap["high"]["median"], "vs",
      gap["low"]["company"], gap["low"]["median"], "差", gap["diff"])
print("峰值", peak, "低谷", low)
print("公司数", len(companies), "月份数", len(months))
print("数据包", round(os.path.getsize(os.path.join(OUT, "dashboard-data.js")) / 1024), "KB")
