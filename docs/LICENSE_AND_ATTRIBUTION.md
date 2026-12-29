# Source licenses and credits

This is the FinSeries-74K repository edition of the [v1.0 attribution file](https://www.kaggle.com/datasets/ujjwalchowdhury/finseries-74k). Paths below refer to files in the dataset download.

**Corrections to v1.0 notices.** The original build used the retrieval year for the Australian credit. This guide uses [APRA's requested 2024 attribution](https://www.apra.gov.au/copyright). The Delaware public-domain labels appear on the four individual records linked below. The [portal terms](https://opendatacouncil.delaware.gov/open-data-portal-terms-of-service/) address warranties. Kaggle version 2 has the same corrections. Only `manifest.json` keeps the old year and the old Delaware link, because the study code checks its hash. For the project's own contributions, see [LICENSE.md](../LICENSE.md).

The parts made for this dataset (joins, splits, extra fields, benchmark, code and texts) are under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. This does not change the licence of any source.

Check the linked terms for each source before reuse.

## Texas Comptroller, Mixed Beverage Sales Receipts

- Used in: `texas_venues_monthly`, `texas_owners_monthly`, `texas_county_bars_monthly`
- Source: https://data.texas.gov/d/g5bj-yb6k
- Licence: Public domain, https://comptroller.texas.gov/about/policies/privacy.php
- Credit: Texas Comptroller of Public Accounts, Mixed Beverage Sales Receipts, data.texas.gov
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## Texas Comptroller, Sales Tax Allocation

- Used in: `texas_city_tax_monthly`, `texas_county_tax_monthly`, `texas_district_tax_monthly`
- Source: https://data.texas.gov/d/53pa-m7sm and https://data.texas.gov/d/qsh8-tby8
- Licence: Public domain, https://comptroller.texas.gov/about/policies/privacy.php
- Credit: Texas Comptroller of Public Accounts, Sales Tax Allocation, data.texas.gov
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## State of Delaware, payments of state departments

- Used in: `delaware_entities_weekly`, `delaware_entities_monthly`, `delaware_divisions_weekly`
- Source: https://data.delaware.gov/d/5s6n-7hpx and https://data.delaware.gov/d/cbcj-ys58
- Licence: Public domain, as identified on each source record above.
- Credit: State of Delaware, Department of Finance, Division of Accounting, data.delaware.gov
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## State of Delaware, purchase card spending

- Used in: `delaware_entities_weekly`, `delaware_card_categories_weekly`
- Source: https://data.delaware.gov/d/nurt-5rqw and https://data.delaware.gov/d/c5fg-t3xx
- Licence: Public domain, as identified on each source record above.
- Credit: State of Delaware, Department of Finance, Division of Accounting, data.delaware.gov
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## Los Angeles City Controller, Checkbook L.A. Data

- Used in: `los_angeles_departments_weekly`
- Source: https://controllerdata.lacity.org/d/pggv-e4fn
- Licence: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- Credit: Los Angeles City Controller, Checkbook L.A. Data, controllerdata.lacity.org, CC BY 4.0
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## US Treasury, Unemployment Trust Fund account statements

- Used in: `us_unemployment_accounts_weekly`, `us_unemployment_balances_monthly`
- Source: https://fiscaldata.treasury.gov/datasets/unemployment-trust-funds-report-selection/
- Licence: Open licence statement of Fiscal Data, https://fiscaldata.treasury.gov/about-us/
- Credit: US Department of the Treasury, Bureau of the Fiscal Service, Fiscal Data
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## US Small Business Administration, 7(a) and 504 loan data

- Used in: `sba_7a_states_weekly`, `sba_504_states_monthly`, `sba_state_sectors_monthly`, `sba_credit_events_monthly`, `sba_credit_rates_monthly`
- Source: https://data.sba.gov/dataset/7a-504-foia
- Licence: U.S. Government Works (public domain), https://www.usa.gov/publicdomain/label/1.0/
- Credit: U.S. Small Business Administration, 7(a) and 504 FOIA data
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## OSFI, balance sheets of banks in Canada

- Used in: `canada_banks_monthly`, `canada_banks_detail_monthly`
- Source: https://open.canada.ca/data/en/dataset/91ed76b4-a1a2-4f87-9c4c-59cd64f7a9de
- Licence: Open Government Licence - Canada, https://open.canada.ca/en/open-government-licence-canada
- Credit: Contains information licensed under the Open Government Licence - Canada. Office of the Superintendent of Financial Institutions
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## APRA, monthly statistics of deposit-taking institutions

- Used in: `australia_banks_monthly`, `australia_banks_detail_monthly`
- Source: https://www.apra.gov.au/news-and-publications/monthly-authorised-deposit-taking-institution-statistics
- Licence: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- Credit: © Australian Prudential Regulation Authority 2024, monthly statistics of authorised deposit-taking institutions, CC BY 4.0
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## National Credit Card Center (Taiwan), card spending by region, industry and age

- Used in: `taiwan_cards_monthly`
- Source: https://data.gov.tw/dataset/38319 and https://data.gov.tw/dataset/38320
- Licence: Open Government Data License, version 1.0 (Taiwan), https://data.gov.tw/en/license
- Credit: Banking Bureau, Financial Supervisory Commission, Executive Yuan, R.O.C., 2026: Consumption patterns of cardholders at different age groups in the six municipalities (38319) and Cardholders' spending patterns in 16 counties across different age groups (38320). Released under the Open Government Data License, version 1.0, https://data.gov.tw/license. Data of the National Credit Card Center
- Changes: added up by step and owner, cleaned, joined and split as described in `PUBLIC_RECORDS.md` and `manifest.json`.

## Multimodal Banking Dataset (MBD) and MBD-mini, ai-lab

The main event files come from MBD. The build uses a second fold mapping from MBD-mini for the client splits.

- Used in: `mbd_clients_weekly`, `mbd_portfolios_weekly`, `mbd_groups_weekly`, `mbd_groups_extra_weekly`, `mbd_synthetic_clients_weekly`, `mbd_clients_weekly_check`, `mbd_clients_weekly_final`, `mbd_clients_weekly_reserve`, and the files `features/mbd_calendar_weekly.parquet`, `features/mbd_clients.parquet`, `labels/mbd_client_labels_weekly.parquet`, `all_clients/clients.parquet`, `all_clients/payments_weekly.parquet`, `all_clients/app_use_weekly.parquet`, `all_clients/dialogues_weekly.parquet`, `all_clients/purchases_monthly.parquet`
- Source: https://huggingface.co/datasets/ai-lab/MBD and https://huggingface.co/datasets/ai-lab/MBD-mini
- Paper: https://arxiv.org/abs/2409.17587
- Licence: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- Credit: Multimodal Banking Dataset (MBD) by Dzhambulat Mollaev, Ivan Kireev, Mikhail Orlov, Alexander Kostin, Ivan Karpukhin, Maria Postnova, Gleb Gusev and Andrey Savchenko, https://huggingface.co/datasets/ai-lab/MBD, licence CC BY 4.0, https://creativecommons.org/licenses/by/4.0/, described in "Multimodal Banking Dataset: Understanding Client Needs through Event Sequences", https://arxiv.org/abs/2409.17587. Changed here.
- Changes: payments, app use and dialogues added up by week; clients chosen by activity and drawn at random; random sets of clients added together; in totals each payment counted for at most 248,940,208; near copies removed; extra fields and answers computed; dialogue vectors projected onto 16 components; clients renamed and put into a new order; made-up clients stitched together from quarters of real ones. The calendar was made by us from the public holidays of Russia.
- The authors of MBD have not reviewed or endorsed this dataset.
