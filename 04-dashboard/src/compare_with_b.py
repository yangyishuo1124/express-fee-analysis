# -*- coding: utf-8 -*-
"""
B → D 对账脚本（成员 D）

用途：B 交付 02-statistics 的结构化统计结果后，逐项与本模块（D）的
data/stat_result.json 对账，输出差异、原因与结论，写入 data/b_diff_report.md。

用法：
    cd 04-dashboard/src
    python compare_with_b.py                    # 自动查找 B 的产物
    python compare_with_b.py <B的json路径>        # 指定文件

B 未交付时，脚本仍会运行，输出一份「待对账清单」，说明需要 B 提供哪些字段。
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(BASE)
MINE = os.path.join(BASE, "data", "stat_result.json")
REPORT = os.path.join(BASE, "data", "b_diff_report.md")

# B 可能使用的位置，按优先级尝试
CANDIDATES = [
    os.path.join(REPO, "02-statistics", "output", "stat_result.json"),
    os.path.join(REPO, "02-statistics", "results", "stat_result.json"),
    os.path.join(REPO, "02-statistics", "output", "statistics.json"),
    os.path.join(REPO, "02-statistics", "stat_result.json"),
]

TOL = 0.02  # 金额允许误差（元），涵盖四舍五入


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def find_b():
    if len(sys.argv) > 1:
        return sys.argv[1] if os.path.exists(sys.argv[1]) else None
    for p in CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def num(x):
    try:
        return float(x)
    except Exception:
        return None


def cmp_item(name, mine, theirs, unit=""):
    a, b = num(mine), num(theirs)
    if a is None or b is None:
        return (name, "—", "—", "无法比较", "字段缺失或非数值")
    d = round(a - b, 4)
    if abs(d) <= TOL:
        verdict = "一致"
        reason = "差异在四舍五入容差内"
    else:
        verdict = "不一致"
        reason = "需核对分母或筛选条件"
    return (name, f"{a:g}{unit}", f"{b:g}{unit}", f"{d:+g}", verdict + "；" + reason)


def main():
    mine = load(MINE)
    bpath = find_b()
    lines = ["# B → D 统计口径对账报告", ""]
    lines.append("生成方式：`cd 04-dashboard/src && python compare_with_b.py`")
    lines.append("")

    if not bpath:
        lines += [
            "## 状态：待 B 交付",
            "",
            "未在 `02-statistics/` 下找到结构化统计产物，以下位置会被依次尝试：",
            "",
        ]
        lines += ["- `%s`" % os.path.relpath(p, REPO) for p in CANDIDATES]
        lines += [
            "",
            "## 需要 B 提供的字段（数据契约）",
            "",
            "| 字段 | 类型 | 含义 | D 的用途 |",
            "| --- | --- | --- | --- |",
            "| `scope.records` | int | 参与统计的记录数（分母） | 与 D 的分析样本 5853 keep 对比 |",
            "| `scope.raw_rows` / `scope.clean_rows` | int | 清洗前/后行数 | 与 A 的 log.json 三方对齐 |",
            "| `scope.keep_outlier` | bool | 是否保留 is_outlier 的高额记录 | 定稿口径为保留并标记 33 条 350 元记录 |",
            "| `kpi.count / sum / mean / median / max / min` | number | 全量描述统计 | 与页面 KPI 逐项对账 |",
            "| `byCompany[]` | list | 每家公司 records、share、mean、median | 图 1、图 2 与明细表对账 |",
            "| `byMonth[]` | list | 每月 count、sum、mean | 图 3、图 4 对账 |",
            "| `byType[]` | list | 寄件/收件 count、sum、mean | 结论三对账 |",
            "| `missing_policy` | string | 缺失 company 的处理方式（剔除 / 记为未知公司） | 解释与 C 的 6195 条差异 |",
            "",
            "## D 侧当前口径（供 B 对齐）",
            "",
            "| 项目 | 值 | 来源 |",
            "| --- | --- | --- |",
            "| 原始行数 | %s | `data/raw` + `01-cleaning/results/log.json` |" % mine["scope"]["rawRows"],
            "| A 清洗后 | %s | `01-cleaning/results/cleaned.csv` |" % mine["scope"]["cleanedRows"],
            "| 高额记录 | %s | `is_outlier = 1`，均为 350 元，按定稿保留并标记 |" % mine["scope"]["outlierRows"],
            "| 分析样本 | %s | A 清洗后 keep 全量 |" % mine["scope"]["analysisRows"],
            "| 均值 / 中位数 | %s / %s 元 | 含高额记录的全量计算 |" % (mine["kpi"]["mean"], mine["kpi"]["median"]),
            "",
            "拿到 B 的产物后重新执行本脚本，即可生成逐项差异表。",
        ]
        open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("B 未交付，已输出待对账清单：", os.path.relpath(REPORT, REPO))
        return

    b = load(bpath)
    lines += ["B 的产物：`%s`" % os.path.relpath(bpath, REPO), ""]

    bscope = b.get("scope", {})
    bk = b.get("kpi", {})
    rows = []
    rows.append(cmp_item("记录数（分母）", mine["scope"]["analysisRows"], bscope.get("records", bk.get("count"))))
    for k in ("sum", "mean", "median", "max", "min"):
        rows.append(cmp_item("amount " + k, mine["kpi"].get(k), bk.get(k), " 元"))

    bcomp = {x.get("company"): x for x in b.get("byCompany", []) if x.get("company")}
    for x in mine["byCompany"]:
        y = bcomp.get(x["company"])
        if not y:
            rows.append((x["company"] + " 记录数", str(x["count"]), "—", "无法比较", "B 结果中无该公司"))
            continue
        rows.append(cmp_item(x["company"] + " 记录数", x["count"], y.get("count", y.get("records"))))
        rows.append(cmp_item(x["company"] + " 均值", x["mean"], y.get("mean"), " 元"))
        rows.append(cmp_item(x["company"] + " 中位数", x["median"], y.get("median"), " 元"))

    lines += ["| 指标 | D | B | 差值 | 判定 |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s |" % r)

    bad = [r for r in rows if r[4].startswith("不一致")]
    lines += ["", "## 结论", ""]
    if bad:
        lines.append("共 %d 项不一致，需与 B 核对分母、异常值口径与缺失值处理。重点项：" % len(bad))
        lines += ["- %s：D=%s，B=%s，差 %s" % (r[0], r[1], r[2], r[3]) for r in bad[:11]]
    else:
        lines.append("全部指标在容差范围内一致，B→D 口径对齐完成。")

    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("对账完成，差异 %d 项，报告：%s" % (len(bad), os.path.relpath(REPORT, REPO)))


if __name__ == "__main__":
    main()
