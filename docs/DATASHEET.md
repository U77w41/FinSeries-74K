# FinSeries-74K dataset guide

**Version 1.0** · Ujjwal Chowdhury · [Kaggle release](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k) · [Study code](../experiments/README.md)

FinSeries-74K lets researchers test forecasts on new owners, study changes across dates, and measure how weighting, feature timing and aggregation affect a benchmark. Earlier working files call it *Money Follows My Brother*. The build used public records collected through 26 December 2026 and the published Multimodal Banking Dataset. Kaggle version 1 was released on 27 December 2026. Version 2 followed on 29 December 2026 and changes four text files, not the data.

## What a row represents

A row is one series at one weekly or monthly step. Each panel has a `series_id`, `split`, `date`, `valid_flag` and one or more targets. Weeks run Thursday through Wednesday and carry Wednesday's date. A monthly label is the first day of the month, including for a balance measured at month end. Dates identify the reporting period. Release dates can be later.

| Files in the download | Purpose |
| --- | --- |
| `manifest.json`, `panel_inventory.csv` | Schema, upstream revisions, units, cutoffs, ownership and checks |
| `panels/` | 25 panels available for training. Select rows with `split == "train"` |
| `check/` | Taiwan card spending and the check, final and reserve bank cohorts |
| `later/` | 214,133 later rows for public series used in fitting |
| `features/`, `later/features/` | Auxiliary fields aligned with the panels |
| `benchmark.csv`, `series_owners.csv` | Public forecast windows and owner assignments |
| `labels/`, `all_clients/` | Bank outcomes, registry and sparse event tables |
| `optional/` | 1,519 additional groups and 5,000 simulated histories, outside the headline count |
| `evidence/`, `verification.json` | Build diagnostics, provenance and integrity checks |

The 25 main panels and four check panels comprise **74,210 series and 8,184,166 rows**. [View the inventory](../data/panel_inventory.csv) for exact per-panel dates and units. Values are in their source currencies and nominal units. Source figures may be revised. For public data, `valid_flag=0` denotes an observation and `valid_flag=2` denotes a missing step stored as zero.

## How the splits work

[Public records](PUBLIC_RECORDS.md) include government payments, sales, taxes, loan approvals, unemployment account flows, balance sheets and card spending. The build maps related owners to a common split. Some panels measure the same underlying transactions. Check `same_money` and apply `strict_train_end_date` when pooling. The 5,147 public windows include 1,011 validation, 898 test, 2,932 later and 306 separate Taiwan check windows. Use the validation split to select models. Keep results for unseen owners and later dates separate.

[Bank clients](BANK_CLIENTS.md) come from one institution. Weekly payment counts and turnover include activity in both directions. The main series cover 40,000 training, 7,049 check, 7,042 final and 4,000 reserve clients. A further 5,998 portfolios and 213 transaction groups use clients in the training pool. A transfer cap affects aggregate turnover. Optional simulations reuse blocks of historical activity.

The build screens the first 64 weeks of training clients and the first 32 weeks of evaluation clients. Eligibility requires at least one payment per week on average, activity during the first four and last twelve weeks of the screen, and variation in both channels. For a forward experiment, check whether sample selection used information from the period you plan to predict. The original forecast comparison transfers from later training targets to an earlier period.

## Limitations and intended use

- Training series and evaluation series meet different history and activity criteria. The coverage favors businesses that survived long enough or remained active. Bank histories in the training panel end at randomly selected lengths of 96–103 weeks.
- The bank publisher perturbed dates and numerical fields. The [timing analysis](BANK_DATES.md) describes an estimated aggregate pattern. The size of the noise in amounts is unknown. Float32 storage adds rounding for large values.
- Restrict `past_only` variables to historical context. Check reporting lags and revisions. Use `known_ahead` variables only when genuinely available at the forecast origin. For time-based evaluations, estimate projections using only data available at that date.
- The registry covers 2,191,076 business clients, including 4,846 with no recorded event. Payment, app and dialogue tables are sparse. Purchase labels cover a subset of clients. Filter auxiliary data by role before aggregating. Missing activity records can indicate incomplete coverage.
- Source identifiers are coded and permit joins to the published MBD files. Public histories can match public filings. Use the data for research and teaching. Avoid identification, profiling, trading and decisions about individual businesses or borrowers. The benchmark provides no evidence for credit decisions.

See [source credits and terms](LICENSE_AND_ATTRIBUTION.md) before reuse. The [checksum list](KAGGLE_SHA256.txt) identifies the files of Kaggle version 2. These repository guides clarify several points in the original build documentation. They do not change the v1.0 observations or scoring rules.
