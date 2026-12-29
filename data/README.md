# Aggregate results

The CSV and JSON files here contain summaries, provenance and six example series. Download the [Kaggle dataset](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k) for the panels. All paths inside the inventory refer to that download.

[The index](index.json) records the upstream analysis and SHA-256 checksum of each of 64 files. From the repository root, run `python3 scripts/evidence.py` with assertions enabled. The notebook and local script sequence is in the [study guide](../experiments/README.md).

| Question | Files to read |
| --- | --- |
| What is in the release? | [Panel inventory](panel_inventory.csv), [build summary](build.json), [portfolio filter](mbd_portfolio_kinds.csv) |
| What do the series look like? | [Six example series](example_series.json) |
| How many forecast dates are represented? | [Calendar summary](calendar_summary.csv), [dependence estimates](independent_series.csv) |
| Which models were selected? | [Selection log](selection_log.json), [validation](public_val_summary.csv), [bank check](bank_check_summary.csv) |
| How did the selected configurations perform? | [Public results](public_final_summary.csv), [bank results](bank_final_summary.csv) |
| How certain are the public gains? | [Intervals](public_gain_intervals.csv), [states drawn once for all groups](public_gain_shared_states.csv), [gains by group](public_gain_by_group.csv), [other random seeds](public_gain_by_seed.csv) |
| Does a bank model gain when it is fitted and tested in time order? | [Forward test](bank_forward_test.csv), [effect of the activity rule](bank_activity_rules.csv), [training and check clients](training_client_selection.csv) |
| Does scoring history matter? | [Matched bank histories](bank_matched_history.csv) |
| Do fields transfer to later periods? | [Matched monthly series](monthly_field_stability.csv), [alternative specifications](monthly_field_stability_specs.csv) |
| Which versions were used? | [Benchmark environment](environment.json), [study records](study.json) |

In the public summaries, `MS` denotes months and `W-WED` denotes weeks ending Wednesday. The primary benchmark uses `part=test` and `subset=all`. The column `rel_sql_geo` is the grouped geometric ratio to the seasonal forecast. The separate [channel file](public_final_by_channel.csv) reports means over windows, so its entries do not preserve equal weighting of owners. The original later-period results include extreme AutoETS losses for two unemployment-account tasks.

For the primary bank task, read `window=other_weeks`, `horizon=h05_32` and `subset=all`. The `bank_score` and `log1p_pinball` columns use different transformations. The binary outcome tables describe a separate task.

The index includes the 54 archived study inputs and two additional aggregate files from the same build and temporal analysis, `mbd_portfolio_kinds.csv` and `monthly_field_stability.csv`. Seven more tables come from the [later checks](../experiments/refit_checks.py), which ran after the final model comparison and changed no model choice. Their gains are in percent, and their intervals are 95% percentile intervals. The file with the six example series also states the rule that picks them. They are totals for a county, two states and 30 bank clients, the payroll of a school district and the published deposits of one bank, under the [terms of their sources](../docs/LICENSE_AND_ATTRIBUTION.md). No individual forecasts or client records are stored here.
