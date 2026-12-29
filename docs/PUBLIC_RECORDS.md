# Public records

Adapted from the FinSeries-74K v1.0 public record guide. File paths refer to the [download](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k). See the [source notices](LICENSE_AND_ATTRIBUTION.md) for credits and the [inventory](../data/panel_inventory.csv) for training cutoffs.

9,908 series of 6,404 owners from ten open sources, with downloads completed on 2026-12-26. An owner is the chain, county, state, department or banking group behind a series.

## Sources

| Source | Licence | Panels | From | To |
| :--- | :--- | :--- | :--- | :--- |
| [Texas Comptroller, Mixed Beverage Sales Receipts](https://data.texas.gov/d/g5bj-yb6k) | Public domain | 3 | 2014-01 | 2026-10 |
| [Texas Comptroller, Sales Tax Allocation](https://data.texas.gov/d/53pa-m7sm), [part 2](https://data.texas.gov/d/qsh8-tby8) | Public domain | 3 | 2012-01 | 2026-11 |
| [State of Delaware, payments of state departments](https://data.delaware.gov/d/5s6n-7hpx), [part 2](https://data.delaware.gov/d/cbcj-ys58) | Public domain | 3 | 2010-07 | 2026-10 |
| [State of Delaware, purchase card spending](https://data.delaware.gov/d/nurt-5rqw), [part 2](https://data.delaware.gov/d/c5fg-t3xx) | Public domain | 2 | 2010-07 | 2026-10 |
| [Los Angeles City Controller, Checkbook L.A. Data](https://controllerdata.lacity.org/d/pggv-e4fn) | CC BY 4.0 | 1 | 2017-07 | 2026-06 |
| [US Treasury, Unemployment Trust Fund account statements](https://fiscaldata.treasury.gov/datasets/unemployment-trust-funds-report-selection/) | Open licence statement of Fiscal Data | 2 | 2001-01 | 2026-11 |
| [US Small Business Administration, 7(a) and 504 loan data](https://data.sba.gov/dataset/7a-504-foia) | U.S. Government Works (public domain) | 5 | 1990-10 | 2026-09 |
| [OSFI, balance sheets of banks in Canada](https://open.canada.ca/data/en/dataset/91ed76b4-a1a2-4f87-9c4c-59cd64f7a9de) | Open Government Licence - Canada | 2 | 2012-01 | 2026-10 |
| [APRA, monthly statistics of deposit-taking institutions](https://www.apra.gov.au/news-and-publications/monthly-authorised-deposit-taking-institution-statistics) | CC BY 4.0 | 2 | 2002-09 | 2026-10 |
| [National Credit Card Center (Taiwan), card spending by region, industry and age](https://data.gov.tw/dataset/38319), [part 2](https://data.gov.tw/dataset/38320) | Open Government Data License, version 1.0 (Taiwan) | 1 | 2016-01 | 2026-09 |

## Panels

| Panel | Series (train / val / test) | Channels | Train end |
| :--- | :--- | :--- | :--- |
| `texas_venues_monthly` | 5226 / 871 / 793 | `sales_usd` | 2024-02-01 |
| `texas_owners_monthly` | 155 / 30 / 27 | `sales_usd` | 2024-02-01 |
| `texas_county_bars_monthly` | 74 / 0 / 0 | `sales_usd`, `venues_open` | 2024-02-01 |
| `texas_city_tax_monthly` | 759 / 105 / 156 | `tax_paid_usd` | 2024-03-01 |
| `texas_county_tax_monthly` | 94 / 9 / 17 | `tax_paid_usd`, `towns_tax_paid_usd` | 2024-03-01 |
| `texas_district_tax_monthly` | 232 / 0 / 0 | `tax_paid_usd` | 2024-03-01 |
| `delaware_entities_weekly` | 37 / 11 / 11 | `vendor_usd`, `vendor_lines`, `card_usd`, `card_purchases` | 2025-08-06 |
| `delaware_entities_monthly` | 43 / 10 / 11 | `payroll_usd`, `vendor_usd` | 2024-02-01 |
| `delaware_divisions_weekly` | 135 / 0 / 0 | `vendor_usd`, `vendor_lines` | 2025-08-06 |
| `delaware_card_categories_weekly` | 97 / 0 / 0 | `card_usd`, `card_purchases` | 2025-08-06 |
| `los_angeles_departments_weekly` | 27 / 16 / 2 | `paid_usd`, `payment_lines` | 2025-04-02 |
| `us_unemployment_accounts_weekly` | 28 / 15 / 8 | `deposits_usd`, `withdrawals_usd` | 2025-09-03 |
| `us_unemployment_balances_monthly` | 29 / 15 / 8 | `balance_usd`, `deposits_usd`, `withdrawals_usd`, `other_net_usd` | 2024-03-01 |
| `sba_7a_states_weekly` | 28 / 14 / 8 | `loans`, `approved_usd`, `guaranteed_usd` | 2025-07-09 |
| `sba_504_states_monthly` | 24 / 12 / 6 | `loans`, `approved_usd` | 2024-01-01 |
| `sba_state_sectors_monthly` | 237 / 125 / 64 | `loans`, `approved_usd` | 2024-01-01 |
| `sba_credit_events_monthly` | 22 / 14 / 7 | `charged_off_loans`, `charged_off_usd`, `repaid_loans`, `repaid_loans_original_usd` | 2023-12-01 |
| `sba_credit_rates_monthly` | 22 / 14 / 7 | `losses_per_1000`, `repaid_per_1000` | 2023-12-01 |
| `canada_banks_monthly` | 27 / 3 / 4 | `total_assets_cad_k`, `cash_cad_k`, `loans_cad_k`, `deposits_cad_k`, `equity_cad_k` | 2024-02-01 |
| `canada_banks_detail_monthly` | 15 / 0 / 0 | `securities_cad_k`, `household_loans_cad_k`, `business_loans_cad_k`, `demand_deposits_cad_k`, `term_deposits_cad_k` | 2024-02-01 |
| `australia_banks_monthly` | 26 / 6 / 4 | `loans_aud_m`, `deposits_aud_m` | 2024-02-01 |
| `australia_banks_detail_monthly` | 15 / 0 / 0 | `housing_aud_m`, `business_loans_aud_m`, `household_deposits_aud_m`, `business_deposits_aud_m`, `liquid_aud_m` | 2019-06-01 |
| `taiwan_cards_monthly` | 153 check | `amount_twd`, `payments` | 2022-12-01 |

- `texas_venues_monthly`: Monthly sales of single bars and restaurants in Texas. Sales of alcoholic drinks under a mixed drinks licence, before tax, without food. Split by owner. All series are survivors: training venues have at least 96 months before 2024-02, so few closed in 2020. The file also holds val and test series: train on split == 'train' only. In 2020-03 the COVID-19 pandemic closed bars and restaurants: sales of most venues fell sharply in that month, and the limits ended in 2021-03. Alcohol to go is not in the figures.
- `texas_owners_monthly`: Monthly sales of firms with several bars and restaurants in Texas. Sum over all venues of an owner with usually 3 or more open venues. Same split as the venues. The file also holds val and test series: train on split == 'train' only. In 2020-03 the COVID-19 pandemic closed bars and restaurants: sales of most venues fell sharply in that month, and the limits ended in 2021-03. Alcohol to go is not in the figures.
- `texas_county_bars_monthly`: Monthly sales of bars and restaurants by county in Texas. Sum over the venues of owners in training only. In 2020-03 the COVID-19 pandemic closed bars and restaurants: sales of most venues fell sharply in that month, and the limits ended in 2021-03. Alcohol to go is not in the figures.
- `texas_city_tax_monthly`: Monthly sales tax paid out to towns in Texas. Payment month; most of the sales were two months earlier. Split by county. February, May, August and November also hold quarterly returns, so this season is the filing calendar and not demand.
- `texas_county_tax_monthly`: Monthly sales tax paid out to counties in Texas and to their towns. Second channel: sum over the towns of the county, which have the same split. In a county with one large town it repeats the series of that town in texas_city_tax_monthly. February, May, August and November also hold quarterly returns, so this season is the filing calendar and not demand.
- `texas_district_tax_monthly`: Monthly sales tax paid out to special districts in Texas. The file does not say in which county a district lies, so this panel is for training only. February, May, August and November also hold quarterly returns, so this season is the filing calendar and not demand.
- `delaware_entities_weekly`: Weekly payments of departments, colleges and schools in Delaware. Two ways of paying of one body: vendor payments and purchase cards, each as amount and number. Weeks without a booking are zeros. Negative amounts are corrections.
- `delaware_entities_monthly`: Monthly payroll and vendor payments of public bodies in Delaware. Payroll is paid every second Friday, so a month has two or three paydays. Same split as the weekly panel.
- `delaware_divisions_weekly`: Weekly vendor payments of divisions in Delaware. Parts of the training bodies of the entity panel.
- `delaware_card_categories_weekly`: Weekly card spending by kind of shop in Delaware. Summed over the training bodies only.
- `los_angeles_departments_weekly`: Weekly payments of city departments in Los Angeles. Payments of the main accounting system. Lines are invoice lines, not cheques. Two departments that share an account are joined. The codes 50 to 63 are central accounts of the city and share one split. Salaries are not in this ledger. Ends before the merger of departments of July 2026.
- `us_unemployment_accounts_weekly`: Weekly payroll tax deposits and benefit withdrawals of US states. Net of reversals. Loans, federal grants, interest and other lines are not in the channels. Withdrawals include federal programmes that a state pays out.
- `us_unemployment_balances_monthly`: Monthly flows and balance of the unemployment account of US states. A stock with its flows: balance = last balance + deposits - withdrawals + other flows, exact in 98.9% of the months. Same money and same split as the weekly panel.
- `sba_7a_states_weekly`: Weekly approvals of 7(a) small business loans by US state. Weeks without approvals are zeros; the programme stopped several times (2013, 2018-2019, 2025). The largest loan rose from 2 to 5 million US dollars in 2010-09, so amounts step up there.
- `sba_504_states_monthly`: Monthly approvals of 504 property and equipment loans by US state. The amount is the debenture, the publicly backed part of the project. Its limit rose to 5 million US dollars in 2010-09.
- `sba_state_sectors_monthly`: Monthly 7(a) loans by US state and industry. Two-digit industry codes, with 31-33, 44-45 and 48-49 joined. From 2001-10, when the codes are filled.
- `sba_credit_events_monthly`: Monthly losses and full repayments of 7(a) loans by US state. Repaid amounts are the original loan amounts, not the cash of the month. Losses stand on the day they were booked: 376 losses a month were booked from 2005-08 to 2005-12 and 997 a month in 2006, a backlog. The last month is 2026-08.
- `sba_credit_rates_monthly`: Monthly losses and repayments per 1,000 open 7(a) loans by US state. Rates of the panel sba_credit_events_monthly, with the same backlog: 376 losses a month were booked from 2005-08 to 2005-12 and 997 a month in 2006. Months with fewer than 500 open loans are missing.
- `canada_banks_monthly`: Monthly balance sheets of single banks in Canada. Month-end balances in thousands of Canadian dollars. Banks that bought each other share a split; purchases show as jumps.
- `canada_banks_detail_monthly`: Monthly loans, deposits and securities of banks in Canada by kind. Same banks and split as canada_banks_monthly: the parts of its loans and deposits, and securities, for the banks that hold all of them. For training only, because it repeats the same balance sheets.
- `australia_banks_monthly`: Monthly loans and deposits of single banks in Australia. Month-end balances of residents in millions of Australian dollars, without certificates of deposit. Two reporting forms joined in 2019-07 for the banks whose figures agree in the months that both forms cover. The source has no figures for 14 of the months 2002-07 to 2004-11 (the last: 2004-02); they are marked as missing. 
- `australia_banks_detail_monthly`: Monthly loans and deposits by customer of banks in Australia, 2002 to 2019. The older reporting form alone, which ends in 2019-06. For training only. The source has no figures for 14 of the months 2002-07 to 2004-11 (the last: 2004-02); they are marked as missing. 
- `taiwan_cards_monthly`: Monthly card spending by region and industry in Taiwan. For checks only. Industries were reclassified in 2021-01. The industry `other` holds tax payments by card, with a peak in May that moved to June in 2020, 2021, 2022 and 2025.

## Splits

A hash of the owner's name decides the split: about 70% of the owners are for training, 15% for validation and the rest for the test. The manifest lists overrides, including groups used only for training. An owner has the same split in all panels of its `split_family`. Training rows stop at the train end of the panel, and the rows after it are in `later/`. So there are two kinds of test: new owners (`test`) and known owners at a later time (`later`). Report them apart.

Texas venues and their owners carry codes in place of names. The codes keep names out of the files. They are no protection, because the source is public and the sales can be matched with it.

Balances dated 2024-02-01 are those of 2024-02-29. Public bodies revise their files, so a later download gives slightly different numbers.

## Before training

Apply the strict cutoff in the [panel inventory](../data/panel_inventory.csv) when pooling related weekly and monthly panels. A period label does not establish when a figure was available to forecasters. Restrict history-only fields to the context and check for reporting delays and revisions. For monthly US unemployment balances, allow for float32 rounding when checking dollar-level identities.

- The three panels of Texas bars hold 74% of the training series of the public records. Think about how often each panel is drawn.
- Series of a panel can repeat each other. For a sample of 1,500 of the 5,226 Texas training venues, the [dependence index](../data/independent_series.csv) gives 4.29 effective series across all training dates and 180.77 after the specified closure-related dates are excluded. `evidence/independent_series.csv` has the number for panels with at least five usable training series. It does not say how much a model can learn. Series of pure noise do not repeat each other and count in full.
- No training series is long enough for a full window in (longest series in steps): `texas_venues_monthly` (122), `texas_owners_monthly` (122), `texas_county_bars_monthly` (122), `texas_city_tax_monthly` (147), `texas_county_tax_monthly` (147), `texas_district_tax_monthly` (147), `canada_banks_monthly` (146), `canada_banks_detail_monthly` (146). Train there with shorter contexts.
- A training series needs a certain length before the train end, so owners that closed early are missing. The held-out owners also had to go on after it. The data say little about businesses that fail.

## Benchmark

The horizon is 32 steps. Weekly contexts have up to 256 weeks with a new window every 16 weeks, monthly contexts up to 128 months (Texas venues, Texas chains and Taiwan: 96) and every 8 months. Every forecast step lies after the train end. At most 500 series of a panel are scored in each part, chosen by a hash of their name.

| Part | Windows | Series | Panels |
| :--- | :--- | :--- | :--- |
| `check` | 306 | 153 | 1 |
| `later` | 2,932 | 2,285 | 21 |
| `test` | 898 | 840 | 16 |
| `val` | 1,011 | 899 | 16 |

`mase` is the error of the median and `sql` the error of nine quantiles. Both are divided by the mean change from the same step of the year before, inside the context. Choose between models on `val`. This is the seasonal naive forecast, which repeats the last year, on the parts `test`, `later` and `check`:

| Panel | Part | Channel | Windows | mase | sql |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `texas_venues_monthly` | test | `sales_usd` | 500 | 0.903 | 0.746 |
| `texas_venues_monthly` | later | `sales_usd` | 500 | 0.869 | 0.730 |
| `texas_owners_monthly` | test | `sales_usd` | 27 | 1.001 | 0.846 |
| `texas_owners_monthly` | later | `sales_usd` | 130 | 0.908 | 0.757 |
| `texas_county_bars_monthly` | later | `sales_usd` | 74 | 0.920 | 0.730 |
| `texas_county_bars_monthly` | later | `venues_open` | 74 | 1.296 | 1.035 |
| `texas_city_tax_monthly` | test | `tax_paid_usd` | 156 | 1.943 | 1.625 |
| `texas_city_tax_monthly` | later | `tax_paid_usd` | 500 | 1.802 | 1.498 |
| `texas_county_tax_monthly` | test | `tax_paid_usd` | 17 | 2.276 | 1.961 |
| `texas_county_tax_monthly` | test | `towns_tax_paid_usd` | 17 | 1.681 | 1.397 |
| `texas_county_tax_monthly` | later | `tax_paid_usd` | 94 | 2.106 | 1.830 |
| `texas_county_tax_monthly` | later | `towns_tax_paid_usd` | 94 | 1.635 | 1.343 |
| `texas_district_tax_monthly` | later | `tax_paid_usd` | 223 | 1.810 | 1.502 |
| `delaware_entities_weekly` | test | `vendor_usd` | 33 | 1.196 | 1.059 |
| `delaware_entities_weekly` | test | `vendor_lines` | 33 | 1.092 | 0.875 |
| `delaware_entities_weekly` | test | `card_usd` | 33 | 1.126 | 0.919 |
| `delaware_entities_weekly` | test | `card_purchases` | 33 | 0.960 | 0.774 |
| `delaware_entities_weekly` | later | `vendor_usd` | 111 | 1.185 | 1.031 |
| `delaware_entities_weekly` | later | `vendor_lines` | 111 | 1.095 | 0.876 |
| `delaware_entities_weekly` | later | `card_usd` | 111 | 1.139 | 0.935 |
| `delaware_entities_weekly` | later | `card_purchases` | 111 | 1.107 | 0.899 |
| `delaware_entities_monthly` | test | `payroll_usd` | 11 | 3.192 | 2.832 |
| `delaware_entities_monthly` | test | `vendor_usd` | 11 | 2.158 | 1.908 |
| `delaware_entities_monthly` | later | `payroll_usd` | 43 | 2.848 | 2.496 |
| `delaware_entities_monthly` | later | `vendor_usd` | 43 | 1.984 | 1.739 |
| `delaware_divisions_weekly` | later | `vendor_usd` | 334 | 1.228 | 1.090 |
| `delaware_divisions_weekly` | later | `vendor_lines` | 334 | 1.085 | 0.890 |
| `delaware_card_categories_weekly` | later | `card_usd` | 287 | 1.039 | 0.876 |
| `delaware_card_categories_weekly` | later | `card_purchases` | 287 | 0.940 | 0.757 |
| `los_angeles_departments_weekly` | test | `paid_usd` | 6 | 1.315 | 1.087 |
| `los_angeles_departments_weekly` | test | `payment_lines` | 6 | 1.206 | 1.142 |
| `los_angeles_departments_weekly` | later | `paid_usd` | 81 | 0.955 | 0.831 |
| `los_angeles_departments_weekly` | later | `payment_lines` | 81 | 0.990 | 0.812 |
| `us_unemployment_accounts_weekly` | test | `deposits_usd` | 24 | 0.897 | 0.863 |
| `us_unemployment_accounts_weekly` | test | `withdrawals_usd` | 24 | 0.631 | 0.543 |
| `us_unemployment_accounts_weekly` | later | `deposits_usd` | 84 | 0.730 | 0.707 |
| `us_unemployment_accounts_weekly` | later | `withdrawals_usd` | 84 | 0.565 | 0.515 |
| `us_unemployment_balances_monthly` | test | `balance_usd` | 8 | 0.912 | 0.753 |
| `us_unemployment_balances_monthly` | test | `deposits_usd` | 8 | 0.734 | 0.666 |
| `us_unemployment_balances_monthly` | test | `withdrawals_usd` | 8 | 0.219 | 0.216 |
| `us_unemployment_balances_monthly` | test | `other_net_usd` | 8 | 0.670 | 0.574 |
| `us_unemployment_balances_monthly` | later | `balance_usd` | 29 | 1.167 | 0.998 |
| `us_unemployment_balances_monthly` | later | `deposits_usd` | 29 | 0.971 | 0.884 |
| `us_unemployment_balances_monthly` | later | `withdrawals_usd` | 29 | 0.310 | 0.280 |
| `us_unemployment_balances_monthly` | later | `other_net_usd` | 29 | 0.533 | 0.481 |
| `sba_7a_states_weekly` | test | `loans` | 24 | 1.346 | 1.078 |
| `sba_7a_states_weekly` | test | `approved_usd` | 24 | 1.168 | 0.935 |
| `sba_7a_states_weekly` | test | `guaranteed_usd` | 24 | 1.113 | 0.890 |
| `sba_7a_states_weekly` | later | `loans` | 83 | 1.340 | 1.076 |
| `sba_7a_states_weekly` | later | `approved_usd` | 83 | 1.232 | 1.002 |
| `sba_7a_states_weekly` | later | `guaranteed_usd` | 83 | 1.183 | 0.963 |
| `sba_504_states_monthly` | test | `loans` | 6 | 0.813 | 0.678 |
| `sba_504_states_monthly` | test | `approved_usd` | 6 | 1.129 | 0.903 |
| `sba_504_states_monthly` | later | `loans` | 24 | 0.863 | 0.716 |
| `sba_504_states_monthly` | later | `approved_usd` | 24 | 1.192 | 0.951 |
| `sba_state_sectors_monthly` | test | `loans` | 64 | 1.108 | 0.900 |
| `sba_state_sectors_monthly` | test | `approved_usd` | 64 | 1.201 | 0.992 |
| `sba_state_sectors_monthly` | later | `loans` | 230 | 1.203 | 0.965 |
| `sba_state_sectors_monthly` | later | `approved_usd` | 230 | 1.256 | 1.029 |
| `sba_credit_events_monthly` | test | `charged_off_loans` | 7 | 0.717 | 0.618 |
| `sba_credit_events_monthly` | test | `charged_off_usd` | 7 | 0.969 | 0.830 |
| `sba_credit_events_monthly` | test | `repaid_loans` | 7 | 0.719 | 0.637 |
| `sba_credit_events_monthly` | test | `repaid_loans_original_usd` | 7 | 0.919 | 0.745 |
| `sba_credit_events_monthly` | later | `charged_off_loans` | 22 | 0.869 | 0.727 |
| `sba_credit_events_monthly` | later | `charged_off_usd` | 22 | 0.913 | 0.803 |
| `sba_credit_events_monthly` | later | `repaid_loans` | 22 | 0.873 | 0.713 |
| `sba_credit_events_monthly` | later | `repaid_loans_original_usd` | 22 | 0.953 | 0.769 |
| `sba_credit_rates_monthly` | test | `losses_per_1000` | 7 | 0.769 | 0.651 |
| `sba_credit_rates_monthly` | test | `repaid_per_1000` | 7 | 0.845 | 0.720 |
| `sba_credit_rates_monthly` | later | `losses_per_1000` | 22 | 0.845 | 0.697 |
| `sba_credit_rates_monthly` | later | `repaid_per_1000` | 22 | 1.114 | 0.867 |
| `canada_banks_monthly` | test | `total_assets_cad_k` | 4 | 1.570 | 1.189 |
| `canada_banks_monthly` | test | `cash_cad_k` | 4 | 0.677 | 0.625 |
| `canada_banks_monthly` | test | `loans_cad_k` | 4 | 2.433 | 1.956 |
| `canada_banks_monthly` | test | `deposits_cad_k` | 4 | 1.463 | 0.972 |
| `canada_banks_monthly` | test | `equity_cad_k` | 4 | 0.626 | 0.626 |
| `canada_banks_monthly` | later | `total_assets_cad_k` | 25 | 1.944 | 1.618 |
| `canada_banks_monthly` | later | `cash_cad_k` | 25 | 1.371 | 1.125 |
| `canada_banks_monthly` | later | `loans_cad_k` | 25 | 1.880 | 1.640 |
| `canada_banks_monthly` | later | `deposits_cad_k` | 25 | 1.935 | 1.575 |
| `canada_banks_monthly` | later | `equity_cad_k` | 25 | 2.493 | 2.087 |
| `canada_banks_detail_monthly` | later | `securities_cad_k` | 13 | 2.922 | 2.536 |
| `canada_banks_detail_monthly` | later | `household_loans_cad_k` | 13 | 1.972 | 1.638 |
| `canada_banks_detail_monthly` | later | `business_loans_cad_k` | 13 | 1.743 | 1.498 |
| `canada_banks_detail_monthly` | later | `demand_deposits_cad_k` | 13 | 2.051 | 1.635 |
| `canada_banks_detail_monthly` | later | `term_deposits_cad_k` | 13 | 2.033 | 1.716 |
| `australia_banks_monthly` | test | `loans_aud_m` | 4 | 3.482 | 2.995 |
| `australia_banks_monthly` | test | `deposits_aud_m` | 4 | 4.560 | 4.244 |
| `australia_banks_monthly` | later | `loans_aud_m` | 23 | 2.319 | 1.984 |
| `australia_banks_monthly` | later | `deposits_aud_m` | 23 | 2.309 | 2.003 |
| `taiwan_cards_monthly` | check | `amount_twd` | 306 | 1.037 | 0.875 |
| `taiwan_cards_monthly` | check | `payments` | 306 | 1.208 | 0.953 |

See the [reference table](../data/reference_public.csv) for owner counts. Scores based on few owners can vary widely.

## Extra fields

We tried 165 fields and kept 31. A field stays if it lowers the error of a linear model on owners and years that were not used for the fit. The gain below is the share of the error that it removed in the best test that it passed.

Read the gains with care. The linear model sees only a few lags, so a field marked 'own channels' holds nothing new for a model that reads the whole context. Each field is tested alone, so gains do not add up. The level of 5% holds for each field and not for all 165 together, and 16 of the 31 fields passed a single test only. As a guide to luck: after a shift in time, which destroys their meaning, 9 fields still pass. Compare every model with and without the fields.

| Panel | Field | Kind | Meaning | Best gain | Tests passed |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `texas_venues_monthly` | `area_growth_1m` | past_only | Log growth over 1 months of the other owners' venues in the city (county if fewer than 5), same venues | 1.0% (sales_usd, 1 ahead) | 1 of 2 |
| `texas_city_tax_monthly` | `sales_weekend_days` | known_ahead | Saturdays and Sundays in the month of the taxed sales, two months earlier | 1.0% (tax_paid_usd, 1 ahead) | 2 of 2 |
| `texas_city_tax_monthly` | `sales_friday_saturday_days` | known_ahead | Fridays and Saturdays in the month of the taxed sales, two months earlier | 0.8% (tax_paid_usd, 1 ahead) | 2 of 2 |
| `texas_city_tax_monthly` | `tax_rate_change_12m` | past_only | Log change of the tax rate over 12 months | 0.4% (tax_paid_usd, 1 ahead) | 1 of 2 |
| `texas_city_tax_monthly` | `county_growth_12m` | past_only | Log growth over 12 months of the payments to the other towns of the county | 0.2% (tax_paid_usd, 1 ahead) | 1 of 2 |
| `texas_county_tax_monthly` | `sales_weekend_days` | known_ahead | Saturdays and Sundays in the month of the taxed sales, two months earlier | 2.8% (tax_paid_usd, 1 ahead) | 3 of 4 |
| `texas_county_tax_monthly` | `sales_friday_saturday_days` | known_ahead | Fridays and Saturdays in the month of the taxed sales, two months earlier | 0.5% (towns_tax_paid_usd, 6 ahead) | 1 of 4 |
| `texas_county_tax_monthly` | `growth_breadth` | past_only | Share of the areas of the same split whose payment is above that of a year ago | 1.2% (tax_paid_usd, 1 ahead) | 1 of 4 |
| `texas_district_tax_monthly` | `sales_friday_saturday_days` | known_ahead | Fridays and Saturdays in the month of the taxed sales, two months earlier | 1.1% (tax_paid_usd, 1 ahead) | 1 of 2 |
| `delaware_entities_weekly` | `business_days` | known_ahead | Working days in the week without US federal holidays | 0.7% (card_purchases, 1 ahead) | 4 of 8 |
| `delaware_entities_monthly` | `paydays` | known_ahead | Paydays of the state in the month (2 or 3) | 62.6% (payroll_usd, 1 ahead) | 2 of 4 |
| `delaware_entities_monthly` | `payroll_per_payday_growth_12m` | past_only | Log growth over 12 months of the payroll per payday: staff and pay without the calendar (own channels) | 10.5% (payroll_usd, 1 ahead) | 1 of 4 |
| `delaware_entities_monthly` | `vendor_to_payroll_12m` | past_only | Log of vendor payments against payroll in the last 12 months (own channels) | 0.9% (payroll_usd, 1 ahead) | 1 of 4 |
| `delaware_card_categories_weekly` | `business_days` | known_ahead | Working days in the week without US federal holidays | 0.3% (card_usd, 1 ahead) | 2 of 4 |
| `us_unemployment_accounts_weekly` | `business_days` | known_ahead | Working days in the step without US federal holidays | 0.4% (deposits_usd, 8 ahead) | 2 of 4 |
| `us_unemployment_accounts_weekly` | `days_to_tax_due` | known_ahead | Days from the end of the week to the next quarterly due date of the payroll tax | 1.4% (deposits_usd, 1 ahead) | 2 of 4 |
| `us_unemployment_accounts_weekly` | `steps_of_cover` | past_only | Last published month-end balance divided by the mean withdrawals of a step in the last year (asinh) | 0.8% (deposits_usd, 1 ahead) | 2 of 4 |
| `us_unemployment_accounts_weekly` | `loan_to_withdrawals` | past_only | Outstanding federal loan at the last month end divided by the withdrawals of the last year (asinh) | 0.4% (deposits_usd, 1 ahead) | 1 of 4 |
| `us_unemployment_accounts_weekly` | `others_withdrawal_pulse` | past_only | Median over the other states of the same split of the recent withdrawals against the last year | 5.3% (withdrawals_usd, 8 ahead) | 2 of 4 |
| `us_unemployment_accounts_weekly` | `other_flows` | past_only | Net loans, federal grants, interest and corrections of the last quarter against the usual withdrawals (asinh) | 0.3% (deposits_usd, 8 ahead) | 1 of 4 |
| `us_unemployment_balances_monthly` | `coverage` | past_only | Log of the deposits against the withdrawals of the last year; below 0 the account is drained (own channels) | 4.3% (balance_usd, 6 ahead) | 1 of 8 |
| `us_unemployment_balances_monthly` | `other_flows` | past_only | Net loans, federal grants, interest and corrections of the last quarter against the usual withdrawals (asinh) (own channels) | 4.7% (balance_usd, 6 ahead) | 1 of 8 |
| `sba_7a_states_weekly` | `business_days` | known_ahead | Working days in the step without US federal holidays | 1.4% (loans, 1 ahead) | 6 of 6 |
| `sba_7a_states_weekly` | `others_loans_pulse` | past_only | Median over the other states of the same split of the recent number of loans against the last year | 0.5% (loans, 1 ahead) | 3 of 6 |
| `sba_7a_states_weekly` | `first_draws_to_approvals` | past_only | Log of the amount of loans with a first draw against the amount approved, in the last 13 steps | 0.4% (loans, 8 ahead) | 1 of 6 |
| `sba_credit_events_monthly` | `at_risk_growth_12m` | past_only | Log growth over a year of the loans that are drawn and still open | 16.4% (charged_off_loans, 6 ahead) | 4 of 8 |
| `sba_credit_events_monthly` | `loss_rate_12m` | past_only | Losses of the last 12 months per 1,000 open loans | 7.2% (charged_off_loans, 6 ahead) | 3 of 8 |
| `sba_credit_events_monthly` | `repaid_rate_12m` | past_only | Loans repaid in the last 12 months per 1,000 open loans | 8.0% (repaid_loans, 6 ahead) | 1 of 8 |
| `sba_credit_rates_monthly` | `loss_rate_12m` | past_only | Losses of the last 12 months per 1,000 open loans (own channels) | 3.2% (losses_per_1000, 6 ahead) | 2 of 4 |
| `sba_credit_rates_monthly` | `repaid_rate_12m` | past_only | Loans repaid in the last 12 months per 1,000 open loans (own channels) | 3.5% (repaid_per_1000, 6 ahead) | 1 of 4 |
| `canada_banks_monthly` | `funding_gap` | past_only | Loans minus deposits as a share of the assets (own channels) | 5.1% (deposits_cad_k, 1 ahead) | 1 of 10 |
