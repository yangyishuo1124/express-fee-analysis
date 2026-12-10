# B → D 统计口径对账报告

生成方式：`cd 04-dashboard/src && python compare_with_b.py`

## 状态：待 B 交付

未在 `02-statistics/` 下找到结构化统计产物，以下位置会被依次尝试：

- `02-statistics/output/stat_result.json`
- `02-statistics/results/stat_result.json`
- `02-statistics/output/statistics.json`
- `02-statistics/stat_result.json`

## 需要 B 提供的字段（数据契约）

| 字段 | 类型 | 含义 | D 的用途 |
| --- | --- | --- | --- |
| `scope.records` | int | 参与统计的记录数（分母） | 与 D 的分析样本 5820 对比 |
| `scope.raw_rows` / `scope.clean_rows` | int | 清洗前/后行数 | 与 A 的 log.json 三方对齐 |
| `scope.exclude_outlier` | bool | 是否剔除 is_outlier 记录 | 判定均值差异是否源于异常值 |
| `kpi.count / sum / mean / median / max / min` | number | 全量描述统计 | 与页面 KPI 逐项对账 |
| `byCompany[]` | list | 每家公司 records、share、mean、median | 图 1、图 2 与明细表对账 |
| `byMonth[]` | list | 每月 count、sum、mean | 图 3、图 4 对账 |
| `byType[]` | list | 寄件/收件 count、sum、mean | 结论三对账 |
| `missing_policy` | string | 缺失 company 的处理方式（剔除 / 记为未知公司） | 解释与 C 的 6195 条差异 |

## D 侧当前口径（供 B 对齐）

| 项目 | 值 | 来源 |
| --- | --- | --- |
| 原始行数 | 6293 | `data/raw` + `01-cleaning/results/log.json` |
| A 清洗后 | 5853 | `01-cleaning/results/cleaned.csv` |
| 剔除异常 | 33 | `is_outlier = 1`（均为 350 元） |
| 分析样本 | 5820 | 上述相减 |
| 均值 / 中位数 | 21.47 / 21.3 元 | 剔除异常后计算 |

拿到 B 的产物后重新执行本脚本，即可生成逐项差异表。
