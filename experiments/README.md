# Reproducing FinSeries-74K v1.0

The notebooks keep the original prefix `money_follows_my_brother_` to preserve the release's filenames and checksums. The instructions below supersede historical references to a private build or local directory. Download [Kaggle version 2](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k), which holds the same data as version 1, to use the same input vintage as the study. You can start with the benchmark directly.

Ujjwal Chowdhury used AI coding assistants to develop and debug the notebooks, reviewed the code and ran it across multiple Kaggle instances. Claude Code wrote `refit_checks.py` and ran it on a local computer, and Codex repeated those runs.

## Choose a task

| Goal | Entry point | Input and output |
| --- | --- | --- |
| Try the loader | [public_example.py](../scripts/public_example.py) | Unpacked release, public validation only |
| Check recorded results | [evidence.py](../scripts/evidence.py) | Repository aggregates only |
| Rebuild from upstream sources | [Build notebook](money_follows_my_brother_build_v1.ipynb) | Internet, full CPU session, new panels and metadata |
| Verify the frozen release | [Methods audit](money_follows_my_brother_methods_audit_v1.ipynb) | Unpacked dataset, file integrity and baseline scores |
| Study calendar support, weighting and history length | [Time-series diagnostics](money_follows_my_brother_timeseries_diagnostics_v1.ipynb) | Dataset directory or ZIP, temporal summaries |
| Run the models | [Benchmark notebook](money_follows_my_brother_benchmarks_v1.ipynb) | Kaggle input, GPU recommended for neural models |
| Repeat the later checks | [refit_checks.py](refit_checks.py) | Unpacked dataset, forward bank test and uncertainty of the public gains |

Use a fresh session and output directory for each notebook. Some cells create or replace output directories. To reproduce the full build, the recorded CPU run used `SMOKE=False`, all MBD folds, four cores and 33.7 GB of RAM. The preflight checks call for 99 GB of temporary space and 5 GB of output space. Revisions to upstream public records can change a new build. Record its manifest separately.

## Benchmark on Kaggle

1. Import the [benchmark notebook](money_follows_my_brother_benchmarks_v1.ipynb) and attach the public FinSeries-74K dataset as an input. If several builds are mounted, set `ROOT_OVERRIDE` to the directory containing the desired `manifest.json`.
2. Keep `FAST_SMOKE=True` for the initial validation and check run. Check the logs for skipped components. Internet access is needed for missing packages and uncached model weights. For offline runs, set `ALLOW_PIP_INSTALL=False` and provision the selected dependencies separately.
3. For development at full training budgets use `FAST_SMOKE=False`, `RUN_FINAL_EVAL=False` and `ENFORCE_STRICT_CUTOFF=True`. Keep the test and final panels out of model selection.
4. After deciding on configurations, set `RUN_FINAL_EVAL=True` for the holdout pass. The recorded run used seed 20261226, a Tesla T4 and the [benchmark environment](../data/environment.json). Review the [selection log](../data/selection_log.json) and retain your own output archive separately. A missing component changes the comparison. The saved log names the Chronos checkpoint without pinning an immutable model revision.

### Reading the scores

- Public data have 32-step horizons. Match model and seasonal errors on identical tasks. Average windows and channels per owner within a panel, then owners. For each panel form the ratio of the model's scaled quantile loss to the reference loss. Average log ratios within each transaction group, then across groups, and exponentiate. A relative score of 0.8 means a 20% reduction. Dividing two arithmetic grand means gives a different quantity.
- Bank selection uses `other_weeks` for check clients, leads 5–32, separately for payment counts and turnover. The reference uses the nine empirical deciles of each client's context. Loss averages twice the pinball loss on a scale centered and standardized using the context before an inverse hyperbolic sine transformation. Keep the scoring history fixed when comparing input lengths.
- The main bank evaluation forecasts weeks 33–64, with training targets starting at week 65. The two `same_weeks` evaluations forecast weeks 72–103 and overlap training target dates. Neither establishes forward performance at an unseen future date. A [later test on check clients](../data/bank_forward_test.csv) fits and scores in time order, for one model and one origin. The reserve is excluded from fitted-model evaluation. The independent methods audit includes its reference scores.

## Local checks

Use [requirements.txt](../requirements.txt) for the reader, plots and both local analyses. The model environment is separate. The original runs are described in [study.json](../data/study.json). Run them from the repository root with a ZIP that has `manifest.json` at its root. The second command uses the included temporal aggregates for its cross-checks.

```bash
python3 experiments/run_prepub_audit.py --build-zip /path/to/release.zip --out-dir results/audit
python3 experiments/run_local_followups.py --build-zip /path/to/release.zip --temporal-dir data --out-dir results/followups
```

The later checks also need scikit-learn and LightGBM 4.6. This command takes seconds and compares training and check clients. The docstring of the script lists the model fits, which take 3 to 5 minutes each on five cores.

```bash
python3 experiments/refit_checks.py --build /path/to/unpacked-finseries --work results/refits selection
```

### Verify the inputs

The [code hashes](SHA256SUMS.txt) cover the four notebooks, three follow-up scripts and [loader](money_records.py). Executed notebooks have different hashes because the published sources omit execution metadata and outputs. The build notebook also has small text edits in the guides that it writes. No data or calculation changes. To verify these eight files, run from the repository root

```bash
(cd experiments && shasum -a 256 -c SHA256SUMS.txt)
```

The [dataset checksums](../docs/KAGGLE_SHA256.txt) refer to the 158 individual files inside the unpacked download of Kaggle version 2. The 94 Parquet hashes come from the recorded integrity audit. The remaining hashes come from the frozen build archive, except for the four text files that version 2 changes. To check a local download, run

```bash
checksums="$PWD/docs/KAGGLE_SHA256.txt"
(cd /path/to/unpacked-finseries && shasum -a 256 -c "$checksums")
```

On systems with GNU coreutils, `sha256sum -c` also reads these lists. The repository's guides include clarifications to the original documentation, so apply the dataset checksums to the downloaded files only.
