# 03-validation · 成员 C：规律探索与深度验证

对应任务 **#3**，分支 `task/c-validation`。本目录存放成员 C 的全部代码、过程记录、输出与报告，供下游成员审核与复现。

## 一、本目录做了什么

1. 从 `data/raw/` 的原始数据出发（原始文件只读，未做任何改动），完成数据画像与清洗，得到 6,195 条分析用数据。
2. 按四条线索提炼规律：公司费用的均值与中位数差异、月度高峰低谷与拐点、公司与月份的集中组合、异常与正常记录的费用差异。
3. 把规律改写为 4 个可证伪的假设，逐一给出支持证据、反对证据与判定（Welch t 检验、Mann-Whitney U 检验、Cohen d 效应量）。
4. 用 8 组对照实验检验结论稳定性，并对核心结论执行四种路径的反向检验，记录是否修正。
5. 说明样本局限，全文不把相关关系写成因果关系。

## 二、主要结论（均为修订后口径）

| 编号 | 结论 | 支撑材料 |
|---|---|---|
| 1 | 7 家公司单票费用高度同质，均值极差 2.52 元（11.48%），中位数极差 1.40 元，四分位区间几乎完全重叠 | `output/analysis.json`、`output/figs/fig1_company.png`、`fig6_box.png` |
| 2 | 均值排序不稳健：剔除 350 元封顶值后极差降到 0.60 元，均值最高的公司改变 | `output/稳定性检验.csv`、`output/figs/fig7_stability.png` |
| 3 | 月度总量平稳（变异系数 7.77%），仅 2026-02 出现单点低谷，2025 年同期未重现，不构成季节性 | `output/analysis.json`、`output/figs/fig2_month.png` |
| 4 | 公司与月份的组合差异由份额基数决定，各公司份额标准差平均 2.11 个百分点 | `output/analysis.json` |
| 5 | 异常记录占 0.98%，全部为 350 元封顶值，把均值抬高 1.76 元，中位数不受影响 | `output/假设验证表.csv`、`output/figs/fig3_hist.png` |

假设检验的完整判定：H1（京东高于申通）不成立、H2（2026-02 低谷源于寒假）不成立、H3（各公司份额随月显著变化）不成立、H4（异常值显著抬高均值）部分成立。详见 `output/假设验证表.csv` 与 `report/` 中的报告。

## 三、目录说明

```
03-validation/
  code/
    00_profile.py       原始数据质量画像（只读）
    00b_check.py        补充核查（日期越界、金额异常样式、id 重复）
    01_clean.py         清洗 → 清洗后 CSV、逐条清洗日志、前后对照
    02_analyze.py       描述分析 → analysis.json（图表与文字的唯数据源）
    03_build_html.py    生成离线 HTML（附加成果，归 04-dashboard 时可参考）
    04_figs.py          生成报告静态图
    06_hypothesis.py    假设检验 + 8 组对照实验 + 反向检验 → hypothesis.json 与 3 张 CSV
    07_figs.py          稳定性对照图
    08_build_report.py  生成第 5 章报告 Word
  output/
    快递费用_清洗后.csv  分析用数据（6,195 条 × 10 字段）
    清洗日志_逐条.csv    921 条被处理记录：行号、字段、清洗前后取值、规则编号
    清洗前后对照.csv     行数、id 唯一数、可解析日期与金额数等对照
    质量检查汇总.csv     六类问题的表现、记录数、处理规则
    清洗摘要.json / analysis.json / hypothesis.json
    假设验证表.csv       4 个假设的支持证据、反对证据与判定
    稳定性检验.csv       基准 + 8 组对照实验的样本量与排序结果
    结论修订记录.csv     3 条初稿结论的检验方式、结果、是否修正
    figs/                报告与核对用静态图
  report/               第 5 章：规律探索与深度验证（Word）
  docs/
    自主判断与质疑记录.md  3 项自主判断 + 2 次实质性质疑（含影响与结论）
    AI使用说明.md         使用环节、提示词要点、人工核验、一次实际纠错
    运行记录.md           环境、执行顺序、可现场重跑的复算结果
    上下游交接.md         与 A / B / D 的输入输出约定与遗留项
```

## 三之二、验收对照（任务 #3 清单 → 文件）

| 要求 | 对应文件 |
|---|---|
| 各公司均值与中位数、差异最大的两组 | `output/analysis.json`、`output/figs/fig1_company.png`、`fig6_box.png`（京东 24.50 vs 申通 21.98，差 2.52 元 / 11.48%） |
| 月度峰谷或拐点 | `output/figs/fig2_month.png`、`analysis.json`（CV 7.77%，仅 2026-02 单点低谷） |
| 公司与月份集中组合 | `output/analysis.json`（最大 顺丰×2025-06 83 条，最小 申通×2025-09 9 条） |
| 异常与正常记录均值、异常占比 | `output/假设验证表.csv`、`output/figs/fig3_hist.png`（61 条 / 0.98%，均值 23.19→21.43） |
| ≥4 个可验证假设及支持/反对证据 | `output/假设验证表.csv`（H1–H4） |
| 稳定性检验（寄收、排除异常、改筛选） | `output/稳定性检验.csv`、`output/figs/fig7_stability.png`（基准 + 8 组对照） |
| 反向检验与结论修订 | `output/结论修订记录.csv`、`output/hypothesis.json` 的 `reverse` 字段 |
| 规律分析报告 | `report/` 下的 Word（5 图 6 表） |
| 样本局限、区分相关与因果 | `README.md` 本节与 `docs/自主判断与质疑记录.md` 第三节 |
| ≥3 条有数据支撑的结论 | `README.md` 第二节（5 条） |
| 3 项自主判断 + 2 次实质性质疑 | `docs/自主判断与质疑记录.md` |
| 真实运行记录 | `docs/运行记录.md` |
| AI 使用说明与一次纠错 | `docs/AI使用说明.md` |
| 与 A 复核异常、与 D 核对图表 | `docs/上下游交接.md` |

## 四、复现方式

需要 Python 3.10+，依赖 `pandas`、`numpy`、`matplotlib`、`python-docx`、`scipy`。

```powershell
python -m pip install pandas numpy matplotlib python-docx scipy
python code\01_clean.py        # 读取 data/raw/ 原始 CSV，只读
python code\02_analyze.py      # 生成 analysis.json
python code\06_hypothesis.py   # 假设检验、对照实验、反向检验
python code\07_figs.py         # 稳定性对照图
python code\08_build_report.py # 生成 report/ 中的 Word
```

`03_build_html.py` 依赖本地 `echarts.min.js`，文件头注释中给出了下载地址。

## 五、清洗口径（组内引用以此为准）

原始 6,293 条 → 清洗后 **6,195 条**（删除六字段完全重复 73 条、金额缺失 25 条）。

- 缺失：`date` 空 118 条与 `0000-00-00` 31 条置空并标记；`company` 空 120 条归入“未知公司”，不参与公司排名。
- 重复：完全重复保留首条；同 id 不同内容 20 条改为 `id-D2`。
- 日期：斜杠分隔 187 条统一为 `YYYY-MM-DD`。
- 金额：去“元”27 条、去“（约）”28 条、修正千分位逗号 18 条、“未知”25 条整行剔除。
- 类别：去全角空格 60 条与“状态”后缀，归一为 7 家。
- 异常：负值 −35 元 28 条置缺失；350 元封顶值 33 条保留并标记，共 61 条异常（0.98%）。

## 六、交接与待确认

1. 假设来源统一使用本组同一份清洗数据的分析结果（`analysis.json`）；若成员 B 的统计口径调整，需重跑 `06_hypothesis.py` 同步数值。
2. 封面“成员姓名／学号”为模板空白，需本人填写后并入总报告。
3. 本目录不含任何账号、令牌或个人信息。