# Interpreting weekly payment dates

The [MBD paper, Section 3.3](https://arxiv.org/pdf/2409.17587#page=4) reports that numerical fields and dates were perturbed. The authors do not disclose the parameters. FinSeries-74K evaluates the dates as released. The original date of an individual payment cannot be inferred from the diagnostics below.

## Why the benchmark reports the first four weeks separately

A forecast of activity near the boundary may include payments that occurred before the forecast origin. The benchmark reports weeks 1–4 separately and uses **leads 5–32** for its primary comparison. This convention reduces sensitivity to timing errors. The bank sample still covers only two years from one institution.

The analysis uses daily totals. Under a model of independent uniform displacement by up to 20 days in either direction, some payments with dates in the first three forecast weeks would have occurred before the boundary. Assuming locally constant event intensity, the estimated shares are about 41%, 24% and 7%. The fourth week adds a margin for model uncertainty. These are conditional estimates and do not identify the publisher's exact procedure.

## Evidence and limits

- First differences of daily payment counts show a negative correlation of about −0.483 at lag 41. [Lag correlations](../data/dates_lag_correlation.csv)
- A calendar regression in the [original build](../data/build.json) gave its highest fit at a 20-day half-width, with R² of 0.714. A [separate fit with nonnegative coefficients](../data/date_shift_kernels_best.csv) using a uniform kernel gave 0.704. Both use the same underlying observations.
- The timing model concerns counts. Large transfers and unknown perturbations to amounts make interpretations for turnover less certain. The aggregate calendar was chosen retrospectively. The estimates cannot establish how a model would perform on contemporaneous, unperturbed transactions.

The full timing guide is included in the [dataset download](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k). See the [bank field guide](BANK_CLIENTS.md) for window dates and the [study code](../experiments/README.md) for the follow-up analysis.
