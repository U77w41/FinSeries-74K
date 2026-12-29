# Business banking panels

Adapted from the FinSeries-74K v1.0 bank guide. File paths refer to the [download](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k). The [datasheet](DATASHEET.md) describes selection and [the study guide](../experiments/README.md) gives the evaluation protocol.

The Multimodal Banking Dataset (MBD) registry covers 21,91,076 business clients of one bank. The source includes 94,78,99,612 payments. Weekly panels cover the weeks ending 13 January 2021 through 28 December 2022. App use and dialogue coverage vary. Only a subset of clients has monthly purchase labels.

The publisher added noise to dates and numerical fields. Its magnitude for transaction amounts is unknown. All estimates of timing effects depend on the [working model of date perturbations](BANK_DATES.md).

## Panels

| Panel                            | What                                                                                                        | Series | Channels                          | Use               |
| :------------------------------- | :---------------------------------------------------------------------------------------------------------- | :----- | :-------------------------------- | :---------------- |
| `mbd_clients_weekly`           | Weekly payments and turnover of 40,000 business clients of one bank                                         | 40,000 | `payments`, `turnover`        | training          |
| `mbd_portfolios_weekly`        | Weekly totals of random sets of business clients                                                            | 5,998  | `payments`, `turnover_cap999` | training          |
| `mbd_groups_weekly`            | Weekly totals of all training clients by kind of payment, sender, receiver, and kind of payment by industry | 213    | `payments`, `turnover_cap999` | training          |
| `mbd_groups_extra_weekly`      | Additional weekly totals for the training pool, regions, industries, currencies and pairs of codes          | 1,519  | `payments`, `turnover_cap999` | optional          |
| `mbd_synthetic_clients_weekly` | Made-up clients with 5 to 10 years of history                                                               | 5,000  | `payments`, `turnover`        | optional, made up |
| `mbd_clients_weekly_check`     | Weekly payments and turnover of other business clients, to choose between models                            | 7,049  | `payments`, `turnover`        | checks only       |
| `mbd_clients_weekly_final`     | Weekly payments and turnover of a second set of other business clients                                      | 7,042  | `payments`, `turnover`        | checks only       |
| `mbd_clients_weekly_reserve`   | Weekly payments and turnover of a third set of other business clients                                       | 4,000  | `payments`, `turnover`        | checks only       |

- `payments` is the number of payments in the week. `turnover` is the money in them, in and out together, because the source does not tell the direction.
- `turnover_cap999` counts a payment for at most 24,89,40,208. It shows the shape of a total and not its size: the cap takes away 74% of the money.
- Industries, regions and kinds of payments are codes. Amounts are as the source gives them.
- `mbd_clients_weekly`: The same number of clients was drawn from each of four classes of activity, from 1 to 3 payments a week up to 30 or more. Weeks without payments are real zeros. Each series ends at a random week, 96 to 103 weeks long; an early end does not mean that the client left. By our estimate the moved dates alone cause 68% (most active clients) to 81% (least active) of the weekly movement of turnover, and 27% to 65% of that of payments. With a context of at least 64 weeks every forecast window lies in 2022, so the panel also teaches what happened in these weeks.
- `mbd_portfolios_weekly`: Portfolios are random combinations from the training pool or from one industry within that pool. The release contains 2,000 portfolios of 10 clients, 2,000 of 30 and 1,998 of 100. Both 300-member designs failed the [similarity screen](../data/mbd_portfolio_kinds.csv). The name of a series gives the number of clients. turnover_cap999 counts each payment up to a cap (`payment_cap` in the manifest) and misses 74% of the money. With a context of at least 64 weeks every forecast window lies in 2022, so the panel also teaches what happened in these weeks.
- `mbd_groups_weekly`: The source gives codes and not names for kinds and industries. 4 of the groups lose more than 70% of their payments between the first and the second half of the period. turnover_cap999 counts each payment up to a cap (`payment_cap` in the manifest) and misses 74% of the money. With a context of at least 64 weeks every forecast window lies in 2022, so the panel also teaches what happened in these weeks.
- `mbd_groups_extra_weekly`: Many move together with the overall training pool. turnover_cap999 counts each payment up to a cap (`payment_cap` in the manifest) and misses 74% of the money. With a context of at least 64 weeks every forecast window lies in 2022, so the panel also teaches what happened in these weeks.
- `mbd_synthetic_clients_weekly`: Not real: stitched together from quarters of real training clients, half of them with an added season and half with an added trend. All their dates are invented, so do not join a calendar to them. Never use them for checks.
- `mbd_clients_weekly_check`: These clients are excluded from training panels and training aggregates. Choose on forecast weeks 5 to 32. By our estimate many payments with a date in weeks 1 to 3 were made before the forecast starts.
- `mbd_clients_weekly_final`: These clients are excluded from training panels and training aggregates. Use it once, after all choices are made.
- `mbd_clients_weekly_reserve`: These clients are excluded from training panels and training aggregates. They come from the publisher's folds 3 and 4. Nothing else here uses these folds, except the daily totals behind the study of the dates and the files in `all_clients/`. The purchases of all these clients are known, so hardly any of them stops paying before 2022. Do not compare scores here with those of the other two check panels. Keep it for a later test.

## Things to know before training

- The benchmark begins supervised training targets at week 65, ending 6 April 2022. Training clients were selected using the first 64 weeks. Experiments fitting earlier targets must account for this selection.
- An early end of a series is a random cut. It does not mean that the client left.
- MBD knows the purchases of some clients only (`labelled`). These clients almost never stop paying before 2022, the others stop more often. It seems that they were picked among clients that were still there in 2022. So `labelled` gives away the future, and so does any field that is filled for them only.
- Much of the weekly movement of a small client comes from the moved dates alone: by our estimate 65% for payments and 81% for turnover among clients with 1 to 3 payments a week. These are estimates under an assumed displacement distribution.
- For 2% to 7% of the training clients, depending on the class, one week holds more than 80% of the variation of turnover.
- The made-up clients reuse 13-week blocks from 2022. Whatever happened that year comes back in them again and again.

## Tests

Three fixed windows for clients outside training panels and training aggregates

| Window               | Context                  | Forecast                 | What it shows                                                                                               |
| :------------------- | :----------------------- | :----------------------- | :---------------------------------------------------------------------------------------------------------- |
| `other_weeks`      | 2021-01-13 to 2021-08-18 | 2021-08-25 to 2022-03-30 | Transfer to new clients and dates earlier than the supervised training targets                              |
| `same_weeks_short` | 2021-10-13 to 2022-05-18 | 2022-05-25 to 2022-12-28 | New clients, but weeks that training forecasts too. A gain that shows only here can be memory of the period |
| `same_weeks_long`  | 2021-03-03 to 2022-05-18 | 2022-05-25 to 2022-12-28 | The same with a longer context                                                                              |

- Choose between models on `mbd_clients_weekly_check`, window `other_weeks`, forecast weeks 5 to 32. Use `mbd_clients_weekly_final` once, after all choices are made. `mbd_clients_weekly_reserve` is for a later test.
- By our estimate 41%, 24% and 7% of the payments dated in forecast weeks 1, 2 and 3 were made before the forecast starts. These weeks look too easy, so `bank_score` keeps weeks 1 to 4 apart.
- `other_weeks` uses earlier target weeks. Enforce the week 65 cutoff on training targets even with shorter input contexts.
- A model that trained on the made-up clients has seen quarters of 2022 many times. Judge it on weeks 5 to 19 of `other_weeks`: `bank_score(bank, forecast, last=19)`.
- Leave `turnover_cap99` out in `other_weeks`, because its cap comes from weeks that are forecast there. `payments_year_ago` and `turnover_year_ago` are empty in that window.
- Report `payments` and `turnover` apart, and the four classes of `payments_per_week` too.

The flat forecast of `bank_naive`, as a yardstick. Lower is better:

| Panel                          | Window               | Channel      | Weeks 1 to 4 | Weeks 5 to 32 |
| :----------------------------- | :------------------- | :----------- | :----------- | :------------ |
| `mbd_clients_weekly_check`   | `other_weeks`      | `payments` | 0.540        | 0.606         |
| `mbd_clients_weekly_check`   | `other_weeks`      | `turnover` | 0.432        | 0.504         |
| `mbd_clients_weekly_check`   | `same_weeks_short` | `payments` | 0.519        | 0.582         |
| `mbd_clients_weekly_check`   | `same_weeks_short` | `turnover` | 0.422        | 0.462         |
| `mbd_clients_weekly_check`   | `same_weeks_long`  | `payments` | 0.521        | 0.574         |
| `mbd_clients_weekly_check`   | `same_weeks_long`  | `turnover` | 0.404        | 0.436         |
| `mbd_clients_weekly_final`   | `other_weeks`      | `payments` | 0.537        | 0.604         |
| `mbd_clients_weekly_final`   | `other_weeks`      | `turnover` | 0.431        | 0.495         |
| `mbd_clients_weekly_final`   | `same_weeks_short` | `payments` | 0.521        | 0.591         |
| `mbd_clients_weekly_final`   | `same_weeks_short` | `turnover` | 0.429        | 0.475         |
| `mbd_clients_weekly_final`   | `same_weeks_long`  | `payments` | 0.522        | 0.584         |
| `mbd_clients_weekly_final`   | `same_weeks_long`  | `turnover` | 0.408        | 0.444         |
| `mbd_clients_weekly_reserve` | `other_weeks`      | `payments` | 0.559        | 0.657         |
| `mbd_clients_weekly_reserve` | `other_weeks`      | `turnover` | 0.454        | 0.508         |
| `mbd_clients_weekly_reserve` | `same_weeks_short` | `payments` | 0.532        | 0.606         |
| `mbd_clients_weekly_reserve` | `same_weeks_short` | `turnover` | 0.419        | 0.466         |
| `mbd_clients_weekly_reserve` | `same_weeks_long`  | `payments` | 0.544        | 0.603         |
| `mbd_clients_weekly_reserve` | `same_weeks_long`  | `turnover` | 0.403        | 0.444         |

## Extra fields

The [model comparison](../data/bank_check_summary.csv) tested groups of extra fields. It does not establish a separate benefit for every field. Use the check cohort for feature selection.

Bank fields use payments of the same week or earlier, with a few exceptions. The usual sender, region, industry and working day of a client come from its first 32 weeks, the five largest clients of a set from the first 13, the cap of `turnover_cap99` from the first 64 weeks of the training clients, and the cap of all other capped turnovers from sample payments through 5 January 2022. In weeks without payments the fields about payments are 0.

These can be empty: `app_events`, `app_places`, `bought_last_month`, `clients_gone_quiet`, `dialogues`, `industry_payments`, `industry_turnover`, `other_region_payments`, `others_payments`, `others_turnover`, `outside_office_hours`, `payments_year_ago`, `receivers`, `region_payments`, `region_turnover`, `senders`, `turnover_year_ago`, `weeks_since_payment`.

### Fields that carry a caution

`read_panel(..., fields=True)` leaves these out, `fields="all"` includes them. `labelled` and the two folds are in `features/mbd_clients.parquet`.

| Field                     | Why                                                                                                                                                                                                                        |
| :------------------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `app_events`            | Whether it is empty tells that the client is still there in 2022, so a model can read the future from it                                                                                                                   |
| `app_places`            | Whether it is empty tells that the client is still there in 2022, so a model can read the future from it                                                                                                                   |
| `dialogues`             | Whether it is empty tells that the client is still there in 2022, so a model can read the future from it                                                                                                                   |
| `bought_last_month`     | Whether it is empty tells that the client is still there in 2022, so a model can read the future from it. It is also not certain whether a purchase was made in the reporting month of the source or in the month after it |
| `senders`               | Practically constant: 1 in nearly every week with payments                                                                                                                                                                 |
| `others_payments`       | Practically constant: 0 or empty in nearly every week                                                                                                                                                                      |
| `others_turnover`       | Practically constant: 0 or empty in nearly every week                                                                                                                                                                      |
| `other_region_payments` | Practically constant: 0 or empty in nearly every week                                                                                                                                                                      |
| `labelled`              | Tells that the client is still there in 2022                                                                                                                                                                               |
| `mbd_fold`              | Tells the same as `labelled`, because fold -1 holds the clients without labels                                                                                                                                           |
| `mbd_mini_fold`         | If it is filled, the client has labels, so it tells the same as `labelled`                                                                                                                                               |

### Fields of single clients

| Field                        | Meaning                                                                                                                                                                                                                          |
| :--------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `turnover_cap99`           | Money in the payments of the week, where one payment counts for at most the 99% quantile of the training clients' payments in the first 64 weeks (`client_payment_cap` in the manifest)                                        |
| `turnover_without_largest` | Money in the payments of the week without the largest one                                                                                                                                                                        |
| `largest_payment`          | The largest payment of the week                                                                                                                                                                                                  |
| `typical_payment`          | The typical size of a payment in the week (geometric mean)                                                                                                                                                                       |
| `amount_spread`            | How different the sizes of the payments are (deviation of their logarithms)                                                                                                                                                      |
| `senders`                  | Number of different senders. Nearly always 1, the client itself. Empty if no payment names its sender                                                                                                                            |
| `receivers`                | Number of different kinds of receivers. Empty if no payment names its receiver                                                                                                                                                   |
| `event_kinds`              | Number of different kinds of payments                                                                                                                                                                                            |
| `foreign_payments`         | Number of payments in another currency than the usual one. Rare                                                                                                                                                                  |
| `outside_office_hours`     | Number of payments more than 5 hours from the middle of the working day in the client's region. Empty if the region is not known                                                                                                 |
| `hours_used`               | Number of different hours of the day with a payment                                                                                                                                                                              |
| `others_payments`          | Number of payments whose sender is not the usual one, the client itself. Rare. Empty if either is not known                                                                                                                      |
| `others_turnover`          | Money in the same payments                                                                                                                                                                                                       |
| `other_region_payments`    | Number of payments from another region than the client's. Nearly always 0. Empty if either is not known                                                                                                                          |
| `type_1_payments`          | Number of payments of event type 1                                                                                                                                                                                               |
| `type_1_turnover`          | Money in payments of event type 1                                                                                                                                                                                                |
| `type_46_payments`         | Number of payments of event type 46                                                                                                                                                                                              |
| `type_46_turnover`         | Money in payments of event type 46                                                                                                                                                                                               |
| `type_40_payments`         | Number of payments of event type 40                                                                                                                                                                                              |
| `type_40_turnover`         | Money in payments of event type 40                                                                                                                                                                                               |
| `type_49_payments`         | Number of payments of event type 49                                                                                                                                                                                              |
| `type_49_turnover`         | Money in payments of event type 49                                                                                                                                                                                               |
| `type_11_payments`         | Number of payments of event type 11                                                                                                                                                                                              |
| `type_11_turnover`         | Money in payments of event type 11                                                                                                                                                                                               |
| `type_56_payments`         | Number of payments of event type 56                                                                                                                                                                                              |
| `type_56_turnover`         | Money in payments of event type 56                                                                                                                                                                                               |
| `type_41_payments`         | Number of payments of event type 41                                                                                                                                                                                              |
| `type_41_turnover`         | Money in payments of event type 41                                                                                                                                                                                               |
| `type_50_payments`         | Number of payments of event type 50                                                                                                                                                                                              |
| `type_50_turnover`         | Money in payments of event type 50                                                                                                                                                                                               |
| `type_29_payments`         | Number of payments of event type 29                                                                                                                                                                                              |
| `type_29_turnover`         | Money in payments of event type 29                                                                                                                                                                                               |
| `type_6_payments`          | Number of payments of event type 6                                                                                                                                                                                               |
| `type_6_turnover`          | Money in payments of event type 6                                                                                                                                                                                                |
| `type_13_payments`         | Number of payments of event type 13                                                                                                                                                                                              |
| `type_13_turnover`         | Money in payments of event type 13                                                                                                                                                                                               |
| `receiver_306_payments`    | Number of payments to receiver type 306                                                                                                                                                                                          |
| `receiver_306_turnover`    | Money in payments to receiver type 306                                                                                                                                                                                           |
| `receiver_780_payments`    | Number of payments to receiver type 780                                                                                                                                                                                          |
| `receiver_780_turnover`    | Money in payments to receiver type 780                                                                                                                                                                                           |
| `receiver_1549_payments`   | Number of payments to receiver type 1549                                                                                                                                                                                         |
| `receiver_1549_turnover`   | Money in payments to receiver type 1549                                                                                                                                                                                          |
| `receiver_1569_payments`   | Number of payments to receiver type 1569                                                                                                                                                                                         |
| `receiver_1569_turnover`   | Money in payments to receiver type 1569                                                                                                                                                                                          |
| `app_events`               | Number of recorded uses of the bank's app. Empty before the week to 2022-02-02 and, for clients without labels, until the client first appears in this source, because it may be incomplete                                      |
| `app_places`               | Number of different places where the app was used. Empty in the same weeks                                                                                                                                                       |
| `dialogues`                | Number of dialogues with the bank. Empty before the week to 2021-03-31 and, for clients without labels, until the client first appears in this source                                                                            |
| `bought_last_month`        | How many of four bank products the client bought in the last full month before the week, with the reporting month of the source as the month of the purchase. Empty for clients without labels and before the week to 2022-03-09 |
| `weeks_since_payment`      | Weeks since the last week with a payment; 0 if there was one this week. Empty before the first payment                                                                                                                           |
| `active_weeks_13w`         | Number of weeks with a payment among the last 13. In the first 12 weeks of a series only the weeks so far count, here and in the fields below                                                                                    |
| `payments_mean_4w`         | Mean weekly payments over the last 4 weeks                                                                                                                                                                                       |
| `payments_mean_13w`        | Mean weekly payments over the last 13 weeks                                                                                                                                                                                      |
| `payments_variation_13w`   | Deviation of weekly payments over the last 13 weeks, divided by their mean                                                                                                                                                       |
| `payments_trend_13w`       | Whether payments rise or fall: logarithm of (4-week mean + 1) over (13-week mean + 1)                                                                                                                                            |
| `payments_year_ago`        | Weekly payments 52 weeks earlier. Empty in the first 52 weeks                                                                                                                                                                    |
| `turnover_mean_4w`         | Mean weekly turnover over the last 4 weeks                                                                                                                                                                                       |
| `turnover_mean_13w`        | Mean weekly turnover over the last 13 weeks                                                                                                                                                                                      |
| `turnover_variation_13w`   | Deviation of weekly turnover over the last 13 weeks, divided by their mean                                                                                                                                                       |
| `turnover_trend_13w`       | Whether turnover rise or fall: logarithm of (4-week mean + 1) over (13-week mean + 1)                                                                                                                                            |
| `turnover_year_ago`        | Weekly turnover 52 weeks earlier. Empty in the first 52 weeks                                                                                                                                                                    |
| `bank_payments`            | Number of payments of all training clients, in the same week                                                                                                                                                                     |
| `bank_turnover`            | Capped turnover of all training clients, in the same week                                                                                                                                                                        |
| `industry_payments`        | Number of payments of all training clients in the client's industry, in the same week                                                                                                                                            |
| `industry_turnover`        | Capped turnover of all training clients in the client's industry, in the same week                                                                                                                                               |
| `region_payments`          | Number of payments of all training clients in the client's region, in the same week                                                                                                                                              |
| `region_turnover`          | Capped turnover of all training clients in the client's region, in the same week                                                                                                                                                 |

### More fields of sets and groups

Sets and groups also have the fields about the past from the table above, where turnover means the capped one, `turnover_cap999`.

| Field                             | Meaning                                                                                                                         |
| :-------------------------------- | :------------------------------------------------------------------------------------------------------------------------------ |
| `active_clients`                | Number of clients with a payment in the week                                                                                    |
| `largest_client_payments_share` | Share of the week's payments that one client made, the highest                                                                  |
| `largest_client_turnover_share` | Share of the week's capped turnover that one client made, the highest                                                           |
| `turnover_uncapped`             | Turnover without the cap. Single huge payments rule it, so do not use it as a target                                            |
| `payments_without_top5`         | Number of payments without the 5 clients that had the highest capped turnover in the first 13 weeks: what is left if they leave |
| `turnover_cap999_without_top5`  | Capped turnover without the same 5 clients                                                                                      |
| `new_clients`                   | Number of clients whose first payment in this group since the data begin is in this week. Too high in the first months          |
| `clients_gone_quiet`            | Number of clients whose last payment in this group was exactly 13 weeks ago. Empty in the first 13 weeks                        |

## Other files

### `features/mbd_calendar_weekly.parquet`

Join on `date`.

| Column                    | Meaning                                                                        |
| :------------------------ | :----------------------------------------------------------------------------- |
| `working_days`          | Working days in the week, weighted over an estimated 41-day window             |
| `december_working_days` | Working days of December in the week, weighted over an estimated 41-day window |
| `month_end_days`        | Last days of a month in the week, weighted over an estimated 41-day window     |
| `quarter_end_days`      | Last days of a quarter in the week, weighted over an estimated 41-day window   |
| `year_end_days`         | Last day of the year in the week, weighted over an estimated 41-day window     |
| `season_sin`            | Place in the year as a circle, first number. Not blurred                       |
| `season_cos`            | Place in the year as a circle, second number. Not blurred                      |

### `features/mbd_clients.parquet`

Join on `series_id`.

| Column                | Meaning                                                                                                    |
| :-------------------- | :--------------------------------------------------------------------------------------------------------- |
| `panel`             | The panel of the client's series                                                                           |
| `series_id`         | The name of the series                                                                                     |
| `mbd_client_id`     | The id of the client in the source, to join rows with the Multimodal Banking Dataset                       |
| `mbd_fold`          | The fold of the client in the source. Fold -1 holds the clients without labels                             |
| `mbd_mini_fold`     | The fold of the client in the small version of the source, MBD-mini. Empty if it is not in there           |
| `role`              | What the client may be used for: train, check, final or reserve. Train only on clients with the role train |
| `labelled`          | Whether the source gives the client's purchases. For reports only, never an input                          |
| `payments_per_week` | Class of activity when the client was chosen: by the first 64 weeks for training, else 32                  |
| `industry`          | Code of the client's industry                                                                              |
| `region`            | Code of the client's region                                                                                |
| `mean_payments_32w` | Mean weekly payments in the first 32 weeks                                                                 |
| `mean_turnover_32w` | Mean weekly turnover in the first 32 weeks                                                                 |
| `empty_weeks_32w`   | Share of the first 32 weeks without a payment                                                              |

### `labels/mbd_client_labels_weekly.parquet`

Join on `series_id`, `date`.

| Column                | Meaning                                                                                                                                                                                                                                                                                                       |
| :-------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `goes_quiet_13w`    | 1 if a client with a payment in the last 13 weeks makes none in the next 13. Empty if it was quiet already, if fewer than 13 weeks follow in the source, and before the week to 2022-03-30 in the training panel and 2021-08-18 in the check panels: until then a client was chosen because it went on paying |
| `drops_by_half_13w` | 1 if the next 13 weeks have less than half the payments of the last 13. Empty for clients with less than one payment a week, and in the same weeks as the answer above                                                                                                                                        |
| `bcard_next`        | 1 if the client buys a bank card in the first full month that begins more than 20 days after the last day of the week. Empty without labels, before the week to 2021-12-15 and after the week to 2022-12-07, because the source has the purchases of February 2022 to January 2023 only                       |
| `cred_next`         | 1 if the client buys a loan in the first full month that begins more than 20 days after the last day of the week. Empty without labels, before the week to 2021-12-15 and after the week to 2022-12-07, because the source has the purchases of February 2022 to January 2023 only                            |
| `zp_next`           | 1 if the client buys payroll service in the first full month that begins more than 20 days after the last day of the week. Empty without labels, before the week to 2021-12-15 and after the week to 2022-12-07, because the source has the purchases of February 2022 to January 2023 only                   |
| `acquiring_next`    | 1 if the client buys card acceptance in the first full month that begins more than 20 days after the last day of the week. Empty without labels, before the week to 2021-12-15 and after the week to 2022-12-07, because the source has the purchases of February 2022 to January 2023 only                   |

### `all_clients/clients.parquet`

Join on `series_id`. 2,191,076 rows. Every client of the source. Take only clients with the role `train` for training.

| Column                       | Meaning                                                                                                                                                                                                                    |
| :--------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `series_id`                | The name of the client, the same as in the panels                                                                                                                                                                          |
| `mbd_client_id`            | The id of the client in the source, to join rows with the Multimodal Banking Dataset                                                                                                                                       |
| `mbd_fold`                 | The fold of the client in the source. Fold -1 holds the clients without labels                                                                                                                                             |
| `mbd_mini_fold`            | The fold of the client in the small version of the source, MBD-mini. Empty if it is not in there                                                                                                                           |
| `role`                     | What the client may be used for: train, check, final or reserve. Train only on clients with the role train                                                                                                                 |
| `labelled`                 | Whether the source gives the client's purchases. Tells that the client is still there in 2022, so it is never an input                                                                                                     |
| `industry`                 | Code of the client's industry: the most frequent one among the senders of its payments in the first 64 weeks. `features/mbd_clients.parquet` looks at the first 32 weeks only, so the two can differ. Empty if not known |
| `region`                   | Code of the client's region, found in the same way                                                                                                                                                                         |
| `panel`                    | The panel in which the client has a series of its own. Empty for most clients                                                                                                                                              |
| `weeks_with_payments`      | Number of weeks with a payment, out of 103. This and the next three columns look at all weeks, so they are never inputs                                                                                                    |
| `payments`                 | Number of payments in all weeks                                                                                                                                                                                            |
| `first_week`               | Last day of the first week with a payment. Empty if there is none                                                                                                                                                          |
| `last_week`                | Last day of the last week with a payment                                                                                                                                                                                   |
| `mbd_mini_in_client_split` | Whether the client is in the published client list of MBD-mini                                                                                                                                                             |
| `mbd_in_client_split`      | Whether the client is in the published client list of MBD                                                                                                                                                                  |
| `mbd_is_balanced`          | 1 if the client is in the publisher's balanced sample                                                                                                                                                                      |

### `all_clients/payments_weekly.parquet`

Join on `series_id`, `date`. 88,583,966 rows. Only weeks with a payment.

| Column       | Meaning                                                                                      |
| :----------- | :------------------------------------------------------------------------------------------- |
| `payments` | Number of payments in the week                                                               |
| `turnover` | Money in these payments, in and out together, because the source does not tell the direction |

### `all_clients/app_use_weekly.parquet`

Join on `series_id`, `date`. 47,857,279 rows. Only weeks with app use. Whether a client is in this file at all tells that it was still there in 2022.

| Column         | Meaning                                                                                                           |
| :------------- | :---------------------------------------------------------------------------------------------------------------- |
| `app_events` | Number of recorded uses of the bank's app in the week. The source is complete only from the week to 2022-02-02 on |
| `app_places` | Number of different places where the app was used in the week                                                     |

### `all_clients/dialogues_weekly.parquet`

Join on `series_id`, `date`. 4,081,818 rows. Only weeks with a dialogue. Whether a client is in this file at all tells that it was still there in 2022.

| Column        | Meaning                                                                                                                                                                                                     |
| :------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `dialogues` | Number of dialogues with the bank in the week. The source is complete only from the week to 2021-03-31 on                                                                                                   |
| `topic_01`  | Topic 1 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_02`  | Topic 2 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_03`  | Topic 3 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_04`  | Topic 4 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_05`  | Topic 5 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_06`  | Topic 6 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_07`  | Topic 7 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_08`  | Topic 8 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_09`  | Topic 9 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers  |
| `topic_10`  | Topic 10 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_11`  | Topic 11 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_12`  | Topic 12 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_13`  | Topic 13 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_14`  | Topic 14 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_15`  | Topic 15 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |
| `topic_16`  | Topic 16 of 16, mean over the dialogues of the week: a principal component of the 768 numbers with which the source describes a dialogue. It has no name. Empty if no dialogue of the week has such numbers |

### `all_clients/purchases_monthly.parquet`

Join on `series_id`, `month`. 12,000,000 rows. Answers and never inputs. Months 2022-02 to 2023-01, for clients with labels only.

| Column               | Meaning                                                                                                                                                                          |
| :------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `month`            | The reporting month: the date in the column `mon` of the source, the last day of a month. It is not certain whether a purchase was made in this month or in the month after it |
| `bcard_target`     | 1 if the client bought a bank card, 0 if not. What the product is, is read from the name of the column                                                                           |
| `cred_target`      | 1 if the client bought a loan, 0 if not. What the product is, is read from the name of the column                                                                                |
| `zp_target`        | 1 if the client bought payroll service, 0 if not. What the product is, is read from the name of the column                                                                       |
| `acquiring_target` | 1 if the client bought card acceptance, 0 if not. What the product is, is read from the name of the column                                                                       |
| `trans_count`      | Published with the purchases. By its name a number of transactions                                                                                                               |
| `diff_trans_date`  | Published with the purchases. By its name a time between transactions                                                                                                            |
| `is_balanced`      | 1 if the client is in the publisher's balanced sample                                                                                                                            |

### Dialogue vectors

Each dialogue has 768 coordinates. To recover the 16 scores, subtract the mean in `evidence/dialogue_projection.csv` and multiply the centred row by the matrix of topic columns. The published weekly values average these scores. The projection uses both years of training clients. Refit it on earlier records for a strict test by date.

In `all_clients/`, a week without a row had no record. Use only clients with the role `train` for training, or the tests above are no longer clean. Coverage can signal later activity. Do not treat absence of an event table row as a confirmed zero when coverage is incomplete.
