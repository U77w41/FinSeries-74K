# FinSeries-74K

**74,210 weekly and monthly financial time series for forecasting research.** The collection combines ten public sources with business banking activity from the Multimodal Banking Dataset (MBD). The benchmark asks how well models transfer to unseen owners and how performance changes over time.

[Download version 2 on Kaggle](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k) · [Datasheet](docs/DATASHEET.md) · [Panel inventory](data/panel_inventory.csv) · [Reproduce the study](experiments/README.md) · [Cite](CITATION.cff)

| Collection | Series | Training series | Coverage |
| --- | ---: | ---: | --- |
| [Public records](docs/PUBLIC_RECORDS.md) | 9,908 | 7,352 | 1990–2026 across sources |
| [Business banking](docs/BANK_CLIENTS.md) | 64,302 | 46,211 | 2021–2022 |
| **Total** | **74,210** | **53,563** | **8,184,166 rows** |

Public records include Texas beverage sales, local sales-tax allocations, state spending, loan approvals and bank balance sheets. The bank panels contain weekly payment counts and turnover for 58,091 individual clients, plus 5,998 sampled portfolios and 213 groups. The totals exclude optional panels, later observations and auxiliary tables.

The [Kaggle release](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k) contains the data. This repository contains the loader, four notebooks, analysis scripts and aggregate results. Version 1.0 retains the original name *Money Follows My Brother* in filenames and metadata.

## Run a validation example

Download Kaggle version 2, which holds the data of version 1.0, and unpack it outside this repository. Locate the folder containing `manifest.json`, `benchmark.csv` and `money_records.py`. From the repository root, with Python 3.12 in a virtual environment, run

```bash
python3 -m pip install -r requirements.txt
python3 scripts/public_example.py /path/to/unpacked-finseries
```

This scores a seasonal forecast of weekly US SBA 7(a) loan approvals. The loader checks use the public validation split. A successful run prints

```text
MASE 1.354044
SQL 1.101044
42 windows, 14 owners, pooled training through 2023-12-27.
```

Here MASE means mean absolute scaled error and SQL means scaled quantile loss. Lower values indicate smaller errors. Add `--all-validation` to check all 39 public validation channels.

To work directly with the [loader](experiments/money_records.py), run the following from the repository root. Each forecast contains nine deciles for each of the next 32 periods.

```python
from pathlib import Path
from experiments import money_records as mr

folder = Path("/path/to/unpacked-finseries")
task = mr.benchmark_task(folder, "sba_7a_states_weekly", "val", "loans")
forecast = mr.seasonal_naive(task)
scores = mr.score(task, forecast)
print(scores[["mase", "sql"]].mean())
```

## Check the saved results

No dataset download is needed for the first command. It uses the Python standard library to verify [64 input files](data/index.json), the forecast calendar and the recorded model choices. The remaining commands use the environment above to regenerate the table bodies in `tables/` and figures in `figures/`.

```bash
python3 scripts/evidence.py
python3 scripts/tables.py
python3 scripts/figures.py
```

| Task | Reference forecast | Recorded reduction in loss |
| --- | --- | ---: |
| [Unseen public owners](data/public_final_summary.csv), monthly | Seasonal repeat | 22.9% |
| Unseen public owners, weekly | Seasonal repeat | 26.2% |
| [Held-out bank clients](data/bank_final_summary.csv), payment count | Client's historical deciles | 5.9% |
| Held-out bank clients, turnover | Client's historical deciles | 3.3% |

The public score combines matched panel ratios geometrically, with equal weight for related groups. Monthly test windows cover only four forecast origins. The bank score covers leads 5–32 on 7,042 clients and uses a separate transformation per client. Bank training targets occur **after** the primary evaluation period. This measures transfer across clients to earlier dates. See the [study protocol](experiments/README.md) before comparing scores.

## Use the splits

- For public data, fit on `train`, tune on `val` and reserve `test` for the chosen configurations. When pooling frequencies, apply each panel's `strict_train_end_date`. Use `valid_flag` to distinguish missing steps from observed zeros.
- For the main bank task, fit on training clients and targets from week 65 onward. Choose configurations on check clients and keep the final and reserve panels separate. The [date guide](docs/BANK_DATES.md) explains why the first four leads are reported separately.
- Filter auxiliary records by client role before forming aggregates. Use the data for research and teaching. Avoid individual credit decisions, identification and profiling.

## Citation and reuse

Ujjwal Chowdhury (2026). *FinSeries-74K: 74,210 Financial Time Series from Public Records and Business Banking*, version 1.0. [Kaggle](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k).

The project's original contributions are covered by [CC BY 4.0](LICENSE.md). Each upstream source retains its terms. See the [source and attribution guide](docs/LICENSE_AND_ATTRIBUTION.md) for provider credits and changes. For corrections, please identify the dataset version, panel and reproduction steps without sharing individual records.
