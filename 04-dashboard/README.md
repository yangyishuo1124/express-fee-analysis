# HTML 可视化与系统集成

成员 D · 开发分支 `task/d-dashboard` · 对应 Issue [#4](https://github.com/yangyishuo1124/express-fee-analysis/issues/4)

第 2 套　题号 10　快递费用统计系统

---

## 一、模块定位

本模块是四人分工链条的最后一环，消费 A 的清洗产物与 C 的验证结论，产出可在普通浏览器直接打开的交互式看板。

```
data/raw/10_快递费用统计系统.csv（6293 条，只读）
        │
        ├─ 01-cleaning（A）   → results/cleaned.csv（5853 条）+ results/log.json（六类问题计数）
        ├─ 02-statistics（B） → 统计口径与指标定义
        ├─ 03-validation（C） → output/analysis.json、output/hypothesis.json（规律验证）
        │
        └─ 04-dashboard（D）  → index.html + data/*.json（本模块）
```

D 不修改原始数据，也不重新实现 A 的清洗逻辑与 C 的假设检验；D 的工作是**按上游口径把结果讲清楚**，并保证页面上每个数字都能追溯到具体文件、字段与计算式。

## 二、目录结构

```
04-dashboard/
├── index.html                  # 看板页面（唯一入口，双击即可打开）
├── assets/
│   └── chart.umd.min.js        # Chart.js 4.4.1 本地副本，离线可用
├── data/
│   ├── dashboard-data.js       # 页面实际渲染的数据包（由 src/build_data.py 生成）
│   ├── stat_result.json        # 全量统计结果
│   ├── clean_meta.json         # 清洗元信息（六类问题计数、前后行数、拒绝原因）
│   └── conclusion.json         # 结论与数据局限
├── src/
│   └── build_data.py           # 数据构建脚本（读上游 → 聚合 → 生成前端数据包）
├── README.md                   # 本文件：数据接口说明 + 运行说明
└── test_record.md              # 测试与修改记录
```

## 三、页面功能

| 区块 | 内容 |
| --- | --- |
| 顶部信息条 | 题号题名、数据来源、数据范围、原始/清洗后/分析样本条数、覆盖维度 |
| 数据筛选 | 月份、快递公司、寄收类型三个下拉，任一变更即联动刷新全部 KPI、图表、明细表与结论 |
| 关键指标 | 记录数、费用合计、平均费用、中位数、最高、最低 |
| 图 1 | 各快递公司记录数占比（环形图） |
| 图 2 | 各公司平均费用与费用中位数（横向分组柱状图） |
| 图 3 | 逐月记录数（柱状图） |
| 图 4 | 逐月费用合计与单均费用（双轴折线图） |
| 图 5 | 公司 × 月份交叉记录数（堆叠柱状图） |
| 分组统计明细 | 各公司记录数、占比、合计、均值、中位数、极值，表尾给出整体合计行 |
| 结论解读 | 4 条主结论 + 1 条「与上游 C 验证结论的对照」，均由当前筛选下的实时数值生成 |
| 指标说明 | 记录粒度、数据范围、每个指标的定义与分母、异常口径、与上游口径的对齐说明 |

图表共 5 幅、覆盖 4 种图表类型（环形图、柱状图、折线图、堆叠柱状图），满足「至少 4 幅、3 种类型」；每幅图下方固定标注标题、坐标轴与单位、图例、数据来源四项。题目要求「用折线图展示逐月记录数与费用合计」，图 4 以折线呈现月度费用合计并在图注中同时给出记录数口径（柱状图 3 展示记录数），两者共用同一月度分母。

## 四、数据接口说明

### 4.1 输入（上游交付物）

| 来源 | 文件 | 使用内容 |
| --- | --- | --- |
| A 清洗 | `01-cleaning/results/cleaned.csv` | 分析主数据：5853 条，含 `is_outlier` 标记列 |
| A 清洗 | `01-cleaning/results/log.json` | 六类问题计数、拒绝原因、清洗前后行数 → 写入 `clean_meta.json` |
| C 验证 | `03-validation/output/hypothesis.json` | 公司差异配对检验（p 值）、月度峰谷 → 结论区对照段 |
| C 验证 | `03-validation/output/analysis.json` | 仅取 `scope.clean_rows`，用于说明口径差异 |
| 原始数据 | `data/raw/10_快递费用统计系统.csv` | 仅在缺少 A 的产物时兜底重算 |

### 4.2 页面实际读取的数据文件

页面只依赖一个数据文件 `data/dashboard-data.js`，通过 `window.DASHBOARD_DATA` 暴露：

```
window.DASHBOARD_DATA = {
  meta:      { rawCount:6293, cleanedCount:5853, analysisCount:5820, outlierCount:33,
               dateRange:["2025-01-01","2026-11-30"], source },
  dict:      { companies:[7项], types:["寄件","收件"], months:["2025-01", ... 共23项] },
  records:   [ [monthIndex, companyIndex, typeIndex, amount], ... ],   // 5820 条明细
  cleanMeta: { counts, rejected, distinctBeforeAfter, comparison },
  conclusion:{ items, limitation },
  upstreamC: { totalRows, rule1:{...}, rule2:{...} },
  anomaly:   { count:33, rawCount:6293, rate }
}
```

`records` 使用「字典索引 + 数值」的紧凑数组，避免重复存储字符串，5820 条明细压缩后约 79 KB，因此页面无需后端、无需联网即可完成任意三维组合筛选。页面中所有数字（KPI、图表、明细表、结论文字）都在浏览器端由 `records` 实时聚合得出，**没有任何写死的统计值**。

### 4.3 输出（供他人复用）

| 文件 | 字段 |
| --- | --- |
| `data/stat_result.json` | `scope`（原始/清洗后/分析样本/异常/日期范围/维度数）、`kpi`（count,sum,mean,median,max,min,q1,q3,std）、`byCompany`、`byMonth`、`byType`、`crossCompanyMonth`、`companyMedianGap`、`peakMonth`、`lowMonth`、`anomaly`、`upstreamC` |
| `data/dashboard-data.js` | 前端数据包，结构见 4.2 |
| `data/clean_meta.json` | 清洗元信息与六类问题计数 |
| `data/conclusion.json` | 结论条目与数据局限 |

`stat_result.json` 同时可作为 B 的统计结果交叉核对源与 C 的复核输入。

## 五、运行说明

### 5.1 直接查看（推荐）

1. 克隆仓库后进入 `04-dashboard/` 目录；
2. 双击 `index.html`，用 Chrome / Edge / Firefox 任一现代浏览器打开；
3. 图表库 `assets/chart.umd.min.js` 为本地文件，断网也能正常显示，无需安装环境、无需启动服务器。

> 若浏览器对本地文件限制较严，可在该目录执行 `python -m http.server 8000`，再访问 `http://localhost:8000/index.html`。

### 5.2 更换同结构新数据后重新生成

1. 用新的同结构 CSV（字段仍为 `id, date, company, amount, type, remark`，UTF-8 编码）替换 `data/raw/10_快递费用统计系统.csv`；
2. 先按 A 的流程重跑 `01-cleaning/clean.py` 生成新的 `results/cleaned.csv`（若暂时没有，本脚本会自动从原始 CSV 按同一规则重算）；
3. 运行构建脚本：

```bash
pip install pandas numpy
cd 04-dashboard/src
python build_data.py
```

4. 脚本输出原始条数、清洗后条数、异常条数、分析样本条数与核心 KPI，并重写 `data/` 下四个文件；
5. 刷新 `index.html`，全部指标、图表、明细表与结论按新数据重新计算，前端代码无需改动。

### 5.3 环境依赖

- 浏览器端：无依赖（Chart.js 已本地化）；
- 构建脚本：Python 3.9+，`pandas`、`numpy`；
- 数据编码：UTF-8（含 BOM），脚本以 `encoding='utf-8-sig'` 读取。

## 六、数据口径与上游对齐

| 环节 | 条数 | 说明 |
| --- | --- | --- |
| 原始数据 | 6293 | 只读，未修改 |
| A 清洗后 | 5853 | 按 A 的规则剔除缺失、重复、无效日期、无法修复的数值 |
| 剔除异常 | 33 | `is_outlier=1`，金额均为 350 元（业务上不可能的单票价格） |
| 分析样本 | 5820 | 页面所有统计的分母 |

**与 C 的口径差异（已知并已报备）**：C 在 03-validation 中保留了 company 缺失的记录并记为「未知公司」，清洗后为 6195 条；D 直接采用 A 的 `cleaned.csv`，其中缺失公司记录已被剔除，因此为 5853 条。差异 342 条全部来自 company 缺失，不影响各公司内部的均值/中位数判断，也不影响峰谷月份结论（两边均为 2025-03 高峰、2026-02 低谷）。该差异已写入页面「指标说明」，并在 Issue #4 中请 A、C 确认。

## 七、与任务书验收项的对应

- [x] 页面展示题号题名、数据范围、指标说明及结论解读，含 5 幅图表、4 种图表类型，标注标题、坐标轴、单位、图例、数据来源。
- [x] 月份、公司、寄收类型三向筛选联动更新，明细表与「计算口径」段支持追溯统计依据，全部结果由数据实时生成。
- [x] 接入 A（cleaned.csv、log.json）与 C（hypothesis.json、analysis.json）成果；更换同结构数据后可重新生成；普通浏览器可直接打开。
- [x] 组织组内测试并根据反馈修订，见 `test_record.md`。
- [x] 用折线图呈现逐月记录数与费用合计，给出 4 条有数据支撑的结论及数据局限。
