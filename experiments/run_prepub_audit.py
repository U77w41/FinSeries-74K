"""Reproducible local pre-publication audit for Money Follows My Brother v1.0.

This script inspects the frozen v1 build archive read-only and emits aggregate
CSV and JSON tables only (no row-level records, no client identifiers, and no
writes outside the output directory). It explicitly refuses to read the sealed
`mbd_clients_weekly_final` and `mbd_clients_weekly_reserve` outcome panels.

Run with Python 3.12+ and numpy, pandas, pyarrow, and scipy installed:
    python3 run_prepub_audit.py \
        --build-zip ../notebook_runs/money_follows_my_brother_build_v1_run_26-12-2026/notebook_outputs.zip \
        --out-dir .
"""
from __future__ import annotations

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pyarrow as pa
from scipy.optimize import nnls

LEVELS = np.arange(1, 10) / 10
EXPECTED_MANIFEST_SHA256 = "36bbf3e450b3e1c8b4658a7b990657f4220ab9e0fee6c7050b1bae83d00ffa1f"
SEALED_PANELS = ("mbd_clients_weekly_final", "mbd_clients_weekly_reserve")

# Holiday calendar copied from build notebook cell 122 / BANK_DATES.md.
DAYS_OFF = [
    ("2021-01-01", "2021-01-10"), ("2021-02-21", "2021-02-23"),
    ("2021-03-06", "2021-03-08"), ("2021-05-01", "2021-05-03"),
    ("2021-05-08", "2021-05-10"), ("2021-06-12", "2021-06-14"),
    ("2021-11-04", "2021-11-07"), ("2021-12-31", "2022-01-09"),
    ("2022-02-23", "2022-02-23"), ("2022-03-06", "2022-03-08"),
    ("2022-05-01", "2022-05-03"), ("2022-05-07", "2022-05-10"),
    ("2022-06-11", "2022-06-13"), ("2022-11-04", "2022-11-06"),
    ("2022-12-31", "2023-01-08"),
]
WORKING_SATURDAYS = ["2021-02-20", "2022-03-05"]


def read_parquet_guarded(zf: ZipFile, member: str, columns: list[str] | None = None) -> pd.DataFrame:
    """Read a Parquet file from the build archive while blocking sealed holdouts.

    Inputs:
        zf: open ZipFile handle for the frozen v1 build archive.
        member: archive-relative path to the Parquet member.
        columns: optional subset of columns to load.
    Returns:
        DataFrame with the requested table or column subset.
    """
    if any(tag in member for tag in SEALED_PANELS):
        raise RuntimeError(f"Refusing to read sealed holdout outcome file: {member}")
    return pd.read_parquet(BytesIO(zf.read(member)), columns=columns)


def ridge_predict(
    train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray, lam: float = 5.0
) -> np.ndarray:
    """Fit standardised ridge regression with an unpenalised intercept and predict.

    Inputs:
        train_x: training design matrix of shape (n_train, p).
        train_y: training response vector of shape (n_train,).
        test_x: evaluation design matrix of shape (n_test, p).
        lam: L2 penalty applied to standardised slope coefficients.
    Returns:
        Predicted responses for test_x as a 1-D float64 array.
    """
    mean = train_x.mean(axis=0)
    scale = train_x.std(axis=0)
    scale[scale < 1e-12] = 1.0
    z = (train_x - mean) / scale
    bias = train_y.mean()
    beta = np.linalg.solve(z.T @ z + lam * np.eye(z.shape[1]), z.T @ (train_y - bias))
    return bias + ((test_x - mean) / scale) @ beta


def audit_delaware_payroll(zf: ZipFile, manifest: dict, bench: pd.DataFrame, out_dir: Path) -> dict:
    """Test whether the Delaware payroll reversal stems from an omitted payday lag.

    Reproduces the audit specification (using only target-month paydays) and
    compares it against differenced paydays, log-differenced paydays, paired
    calendar lags, and a per-payday target transformation.

    Inputs:
        zf: open build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        out_dir: directory where CSV outputs are written.
    Returns:
        Dictionary of summary MAE figures and win counts by period and transition.
    """
    info = manifest["panels"]["delaware_entities_monthly"]
    panel = pd.concat(
        [read_parquet_guarded(zf, info["path"]), read_parquet_guarded(zf, info["later_file"])],
        ignore_index=True,
    ).sort_values(["series_id", "date"])
    feat = pd.concat(
        [read_parquet_guarded(zf, info["fields_file"]), read_parquet_guarded(zf, info["later_fields_file"])],
        ignore_index=True,
    ).sort_values(["series_id", "date"])
    panel["date"] = pd.to_datetime(panel["date"])
    panel["paydays"] = feat["paydays"].to_numpy(dtype=float)

    test_ids = set(
        bench[(bench["panel"] == "delaware_entities_monthly") & (bench["part"] == "test")]["series_id"]
    )
    y = panel["payroll_usd"].astype(float).where(panel["valid_flag"] == 0)
    level = np.sign(y) * np.log1p(y.abs())
    y_pp = y / panel["paydays"]
    level_pp = np.sign(y_pp) * np.log1p(y_pp.abs())

    g = panel.groupby("series_id", observed=True)
    lvl_g = level.groupby(panel["series_id"], observed=True)
    lpp_g = level_pp.groupby(panel["series_id"], observed=True)
    pd_g = panel["paydays"].groupby(panel["series_id"], observed=True)

    rows = pd.DataFrame(
        {
            "series_id": panel["series_id"],
            "split": panel["split"],
            "origin": panel["date"],
            "target_date": panel["date"] + pd.DateOffset(months=1),
            "level": level,
            "change": level - lvl_g.shift(1),
            "seasonal": level - lvl_g.shift(12),
            "outcome": lvl_g.shift(-1) - level,
            "pp_level": level_pp,
            "pp_change": level_pp - lpp_g.shift(1),
            "pp_seasonal": level_pp - lpp_g.shift(12),
            "pp_outcome": lpp_g.shift(-1) - level_pp,
            "p_next": pd_g.shift(-1),
            "p_curr": panel["paydays"],
            "p_lag1": pd_g.shift(1),
            "p_lag12": pd_g.shift(12),
            "next_date": g["date"].shift(-1),
            "next_split": g["split"].shift(-1),
        }
    )
    rows["p_diff"] = rows["p_next"] - rows["p_curr"]
    rows["p_logdiff"] = np.log(rows["p_next"] / rows["p_curr"])
    rows = rows[(rows["next_date"] == rows["target_date"]) & (rows["split"] == rows["next_split"])].dropna()

    cut = pd.Timestamp(info["train_end_date"])
    earlier = pd.date_range(end=cut, periods=60, freq="MS")
    later = pd.date_range(start=cut + pd.DateOffset(months=1), periods=32, freq="MS")
    specs = {
        "base": ["level", "change", "seasonal"],
        "audit_p_next": ["level", "change", "seasonal", "p_next"],
        "diff_paydays": ["level", "change", "seasonal", "p_diff"],
        "logdiff_paydays": ["level", "change", "seasonal", "p_logdiff"],
        "paired_lags": ["level", "change", "seasonal", "p_next", "p_curr", "p_lag1", "p_lag12"],
    }

    records = []
    for month in earlier.append(later):
        origin = month - pd.DateOffset(months=1)
        fit = rows[(rows["split"] == "train") & (rows["target_date"] <= min(origin, cut))]
        hold = rows[
            (rows["split"] == "test")
            & (rows["series_id"].isin(test_ids))
            & (rows["target_date"] == month)
        ]
        if len(hold) != 11:
            continue
        y_true = hold["outcome"].to_numpy(float)
        rec = {
            "period": "earlier" if month <= cut else ("initial" if month == later[0] else "subsequent"),
            "target_date": str(month.date()),
            "p_curr": int(hold["p_curr"].iloc[0]),
            "p_next": int(hold["p_next"].iloc[0]),
        }
        for name, cols in specs.items():
            pred = ridge_predict(fit[cols].to_numpy(float), fit["outcome"].to_numpy(float), hold[cols].to_numpy(float))
            rec[f"mae_{name}"] = float(np.abs(y_true - pred).mean())
        pp_cols = ["pp_level", "pp_change", "pp_seasonal"]
        pred_pp_chg = ridge_predict(
            fit[pp_cols].to_numpy(float), fit["pp_outcome"].to_numpy(float), hold[pp_cols].to_numpy(float)
        )
        pred_pp_lvl = hold["pp_level"].to_numpy(float) + pred_pp_chg
        pred_raw = np.sign(pred_pp_lvl) * np.expm1(np.abs(pred_pp_lvl)) * hold["p_next"].to_numpy(float)
        pred_lvl = np.sign(pred_raw) * np.log1p(np.abs(pred_raw))
        rec["mae_per_payday_target"] = float(np.abs(y_true - (pred_lvl - hold["level"].to_numpy(float))).mean())
        records.append(rec)

    df_res = pd.DataFrame(records)
    df_res.to_csv(out_dir / "delaware_payroll_specs.csv", index=False)
    by_trans = (
        df_res.groupby(["period", "p_curr", "p_next"], as_index=False)
        .agg(
            months=("target_date", "size"),
            base=("mae_base", "mean"),
            audit_p_next=("mae_audit_p_next", "mean"),
            diff_paydays=("mae_diff_paydays", "mean"),
            paired_lags=("mae_paired_lags", "mean"),
            per_payday_target=("mae_per_payday_target", "mean"),
        )
    )
    by_trans.to_csv(out_dir / "delaware_payroll_by_transition.csv", index=False)
    sub = df_res[df_res["period"] == "subsequent"]
    init = df_res[df_res["period"] == "initial"].iloc[0]
    keys = ("base", "audit_p_next", "diff_paydays", "logdiff_paydays", "paired_lags", "per_payday_target")
    return {
        "initial_mae": {k: float(init[f"mae_{k}"]) for k in keys},
        "subsequent_mean_mae": {k: float(sub[f"mae_{k}"].mean()) for k in keys},
        "subsequent_wins_out_of_31": {k: int((sub[f"mae_{k}"] < sub["mae_base"]).sum()) for k in keys[1:]},
        "by_transition": by_trans.to_dict(orient="records"),
    }


def audit_calendar_fields(zf: ZipFile, manifest: dict, bench: pd.DataFrame, out_dir: Path) -> list[dict]:
    """Compare single-date vs differenced vs 4-lag specifications across all 10 calendar audit pairs.

    Inputs:
        zf: open build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        out_dir: directory for CSV output.
    Returns:
        List of result dictionaries, one per panel-field-channel-lead comparison.
    """
    targets = [
        ("texas_city_tax_monthly", "sales_weekend_days", "tax_paid_usd", 1),
        ("texas_city_tax_monthly", "sales_friday_saturday_days", "tax_paid_usd", 1),
        ("texas_county_tax_monthly", "sales_weekend_days", "tax_paid_usd", 1),
        ("texas_county_tax_monthly", "sales_friday_saturday_days", "towns_tax_paid_usd", 6),
        ("texas_district_tax_monthly", "sales_friday_saturday_days", "tax_paid_usd", 1),
        ("delaware_entities_weekly", "business_days", "card_purchases", 1),
        ("delaware_card_categories_weekly", "business_days", "card_usd", 1),
        ("us_unemployment_accounts_weekly", "business_days", "deposits_usd", 8),
        ("us_unemployment_accounts_weekly", "days_to_tax_due", "deposits_usd", 1),
        ("sba_7a_states_weekly", "business_days", "loans", 1),
    ]
    out = []
    for panel_name, field, channel, lead in targets:
        info = manifest["panels"][panel_name]
        period = int(manifest["seasonal_lag"][info["freq"]])
        part = "later" if info["role"] == "train_only" else "test"
        wins = bench[(bench["panel"] == panel_name) & (bench["part"] == part)][["series_id", "last_context_step"]].copy()
        wins["last_context_step"] = pd.to_datetime(wins["last_context_step"])

        p = read_parquet_guarded(zf, info["path"])
        f = read_parquet_guarded(zf, info["fields_file"])
        if "later_file" in info:
            p = pd.concat([p, read_parquet_guarded(zf, info["later_file"])], ignore_index=True)
            f = pd.concat([f, read_parquet_guarded(zf, info["later_fields_file"])], ignore_index=True)
        p = p.sort_values(["series_id", "date"]).reset_index(drop=True)
        f = f.sort_values(["series_id", "date"]).reset_index(drop=True)
        p["date"] = pd.to_datetime(p["date"])
        p["fld"] = f[field].to_numpy(dtype=float)

        y = p[channel].astype(float).where(p["valid_flag"] == 0)
        lvl = np.sign(y) * np.log1p(y.abs())
        g = lvl.groupby(p["series_id"], observed=True)
        fg = p["fld"].groupby(p["series_id"], observed=True)
        sg = p["split"].groupby(p["series_id"], observed=True)
        dg = p["date"].groupby(p["series_id"], observed=True)
        tbl = pd.DataFrame(
            {
                "series_id": p["series_id"],
                "split": p["split"],
                "last_context_step": p["date"],
                "end_date": dg.shift(-lead),
                "end_split": sg.shift(-lead),
                "level": lvl,
                "change": lvl - g.shift(1),
                "seasonal": lvl - g.shift(period),
                "target": g.shift(-lead) - lvl,
                "f_next": fg.shift(-lead),
                "f_curr": p["fld"],
                "f_diff": fg.shift(-lead) - p["fld"],
                "f_lag1": fg.shift(1),
                "f_lagp": fg.shift(period),
            }
        )
        owners = bench[bench["panel"] == panel_name][["series_id", "owner"]].drop_duplicates("series_id")
        tbl = tbl.merge(owners, on="series_id", how="left")
        tbl["owner"] = tbl["owner"].fillna(tbl["series_id"])

        cols_all = ["level", "change", "seasonal", "f_next", "f_curr", "f_diff", "f_lag1", "f_lagp", "target"]
        ok = np.isfinite(tbl[cols_all].to_numpy(float)).all(axis=1)
        cut = pd.Timestamp(info["train_end_date"])
        train = tbl[ok & (tbl["split"] == "train") & (tbl["end_split"] == "train") & (tbl["end_date"] <= cut)]
        hold = tbl[ok].merge(wins, on=["series_id", "last_context_step"], how="inner")

        base_cols = ["level", "change", "seasonal"]
        pred_base = ridge_predict(train[base_cols].to_numpy(float), train["target"].to_numpy(float), hold[base_cols].to_numpy(float))
        err_base = pd.Series(np.abs(hold["target"].to_numpy(float) - pred_base)).groupby(hold["owner"].to_numpy()).mean().mean()
        row = {"panel": panel_name, "field": field, "channel": channel, "lead": lead, "part": part, "n_scored": int(len(hold)), "base_mae": float(err_base)}
        for tag, cols in [
            ("audit_next_only", base_cols + ["f_next"]),
            ("diff_only", base_cols + ["f_diff"]),
            ("paired_4lags", base_cols + ["f_next", "f_curr", "f_lag1", "f_lagp"]),
        ]:
            pred = ridge_predict(train[cols].to_numpy(float), train["target"].to_numpy(float), hold[cols].to_numpy(float))
            err = pd.Series(np.abs(hold["target"].to_numpy(float) - pred)).groupby(hold["owner"].to_numpy()).mean().mean()
            row[f"gain_{tag}"] = float(1.0 - err / err_base)
        out.append(row)
    pd.DataFrame(out).to_csv(out_dir / "calendar_field_lags.csv", index=False)
    return out


def audit_split_peers_and_sba(zf: ZipFile, manifest: dict, bench: pd.DataFrame, out_dir: Path) -> dict:
    """Measure within-split peer feature shifts and diagnose SBA 7(a) `others_loans_pulse`.

    Inputs:
        zf: open build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        out_dir: directory for CSV output.
    Returns:
        Dictionary containing the shift table and exact SBA origin breakdown.
    """
    pairs = [
        ("texas_venues_monthly", "area_growth_1m"),
        ("texas_city_tax_monthly", "county_growth_12m"),
        ("texas_county_tax_monthly", "growth_breadth"),
        ("us_unemployment_accounts_weekly", "others_withdrawal_pulse"),
        ("sba_7a_states_weekly", "others_loans_pulse"),
    ]
    shift_rows = []
    for panel_name, field in pairs:
        info = manifest["panels"][panel_name]
        p = read_parquet_guarded(zf, info["path"], columns=["series_id", "split", "date"])
        f = read_parquet_guarded(zf, info["fields_file"], columns=["series_id", "date", field])
        if not p[["series_id", "date"]].equals(f[["series_id", "date"]]):
            raise ValueError(f"Key mismatch for {panel_name}:{field}")
        p["val"] = f[field].astype(float)
        for split in ("train", "val", "test"):
            sub = p[p["split"] == split]
            s = sub["val"]
            shift_rows.append(
                {
                    "panel": panel_name,
                    "field": field,
                    "split": split,
                    "rows": int(len(s)),
                    "series": int(sub["series_id"].nunique()),
                    "missing_pct": float(100.0 * s.isna().mean()),
                    "mean": float(s.mean()),
                    "std": float(s.std()),
                    "p10": float(s.quantile(0.10)),
                    "p90": float(s.quantile(0.90)),
                }
            )
    pd.DataFrame(shift_rows).to_csv(out_dir / "within_split_feature_shift.csv", index=False)

    # Exact arcsinh pulse reproduction and shutdown check for SBA 7(a) weekly.
    info = manifest["panels"]["sba_7a_states_weekly"]
    df = pd.concat([read_parquet_guarded(zf, info["path"]), read_parquet_guarded(zf, info["later_file"])], ignore_index=True)
    feat = pd.concat([read_parquet_guarded(zf, info["fields_file"]), read_parquet_guarded(zf, info["later_fields_file"])], ignore_index=True)
    df = df.sort_values(["series_id", "date"]).reset_index(drop=True)
    feat = feat.sort_values(["series_id", "date"]).reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    df["rec"] = feat["others_loans_pulse"].astype(float)
    wide = df.pivot(index="date", columns="series_id", values="loans").sort_index()
    valid = df.pivot(index="date", columns="series_id", values="valid_flag").sort_index() == 0
    wide = wide.where(valid)
    recent = wide.rolling(4).mean()
    usual = wide.rolling(52, min_periods=26).mean()
    pulse = np.arcsinh(recent / usual.abs().where(usual.abs() > 0))
    split_map = df.groupby("series_id")["split"].first()
    te_cols = split_map[split_map == "test"].index
    tr_cols = split_map[split_map == "train"].index
    te_rec = df[df["split"] == "test"].pivot(index="date", columns="series_id", values="rec").sort_index()
    loo = pd.DataFrame({c: pulse[[k for k in te_cols if k != c]].median(axis=1) for c in te_cols}, index=pulse.index)
    max_diff = float((loo - te_rec).abs().max().max())
    tr_med = pulse[tr_cols].median(axis=1)
    df["peer_train"] = df["date"].map(tr_med)

    y = df["loans"].astype(float).where(df["valid_flag"] == 0)
    lvl = np.sign(y) * np.log1p(y.abs())
    g = lvl.groupby(df["series_id"], observed=True)
    sg = df["split"].groupby(df["series_id"], observed=True)
    dg = df["date"].groupby(df["series_id"], observed=True)
    tbl = pd.DataFrame(
        {
            "series_id": df["series_id"],
            "split": df["split"],
            "last_context_step": df["date"],
            "end_date": dg.shift(-1),
            "end_split": sg.shift(-1),
            "level": lvl,
            "change": lvl - g.shift(1),
            "seasonal": lvl - g.shift(52),
            "target": g.shift(-1) - lvl,
            "rec": df["rec"],
            "peer_train": df["peer_train"],
        }
    )
    wins = bench[(bench["panel"] == "sba_7a_states_weekly") & (bench["part"] == "test")][["series_id", "owner", "last_context_step"]].copy()
    wins["last_context_step"] = pd.to_datetime(wins["last_context_step"])
    cut = pd.Timestamp(info["train_end_date"])
    ok = np.isfinite(tbl[["level", "change", "seasonal", "rec", "peer_train", "target"]].to_numpy(float)).all(axis=1)
    tr = tbl[ok & (tbl["split"] == "train") & (tbl["end_split"] == "train") & (tbl["end_date"] <= cut)]
    te = tbl[ok].merge(wins, on=["series_id", "last_context_step"], how="inner")
    yt = te["target"].to_numpy(float)
    pb = ridge_predict(tr[["level", "change", "seasonal"]].to_numpy(float), tr["target"].to_numpy(float), te[["level", "change", "seasonal"]].to_numpy(float))
    pr = ridge_predict(tr[["level", "change", "seasonal", "rec"]].to_numpy(float), tr["target"].to_numpy(float), te[["level", "change", "seasonal", "rec"]].to_numpy(float))
    pt = ridge_predict(tr[["level", "change", "seasonal", "rec"]].to_numpy(float), tr["target"].to_numpy(float), te[["level", "change", "seasonal", "peer_train"]].to_numpy(float))
    eb = float(pd.Series(np.abs(yt - pb)).groupby(te["owner"].to_numpy()).mean().mean())
    er = float(pd.Series(np.abs(yt - pr)).groupby(te["owner"].to_numpy()).mean().mean())
    et = float(pd.Series(np.abs(yt - pt)).groupby(te["owner"].to_numpy()).mean().mean())
    by_origin = []
    for orig, sub in te.groupby("last_context_step"):
        idx = sub.index
        by_origin.append(
            {
                "origin": str(orig.date()),
                "base_mae": float(np.abs(sub["target"] - pb[idx]).mean()),
                "split_peer_mae": float(np.abs(sub["target"] - pr[idx]).mean()),
                "train_peer_mae": float(np.abs(sub["target"] - pt[idx]).mean()),
                "split_peer_mean": float(sub["rec"].mean()),
                "train_peer_mean": float(sub["peer_train"].mean()),
            }
        )
    return {
        "max_abs_diff_exact_arcsinh_pulse": max_diff,
        "gain_split_peer": 1.0 - er / eb,
        "gain_train_peer": 1.0 - et / eb,
        "by_origin": by_origin,
    }


def audit_covid_and_drift_baselines(zf: ZipFile, manifest: dict, bench: pd.DataFrame, out_dir: Path) -> dict:
    """Measure COVID denominator inflation and compare seasonal naive vs random walk with median drift.

    Inputs:
        zf: open build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        out_dir: directory for CSV output.
    Returns:
        Dictionary of drift baseline comparisons and summary COVID inflation extremes.
    """
    covid_start, covid_end = pd.Timestamp("2020-03-01"), pd.Timestamp("2022-03-31")
    inf_rows = []
    for panel_name, info in manifest["panels"].items():
        if info["collection"] != "public_records" or info["role"] == "train_only":
            continue
        p = read_parquet_guarded(zf, info["path"])
        p["date"] = pd.to_datetime(p["date"])
        lag = int(manifest["seasonal_lag"][info["freq"]])
        tids = set(bench[(bench["panel"] == panel_name) & (bench["part"] == "test")]["series_id"])
        te = p[(p["split"] == "test") & (p["series_id"].isin(tids))].sort_values(["series_id", "date"])
        if te.empty:
            continue
        for ch in info["channels"]:
            y = te[ch].astype(float).where(te["valid_flag"] == 0)
            diff = (y - y.groupby(te["series_id"], observed=True).shift(lag)).abs()
            in_cov = (te["date"] >= covid_start) & (te["date"] <= covid_end)
            s_all, s_cov, s_non = diff.dropna(), diff[in_cov].dropna(), diff[~in_cov].dropna()
            if len(s_non) and len(s_cov) and s_non.mean() > 0:
                inf_rows.append(
                    {
                        "panel": panel_name,
                        "channel": ch,
                        "freq": info["freq"],
                        "mean_diff_all": float(s_all.mean()),
                        "mean_diff_covid": float(s_cov.mean()),
                        "mean_diff_noncovid": float(s_non.mean()),
                        "covid_to_noncovid_ratio": float(s_cov.mean() / s_non.mean()),
                        "all_to_noncovid_ratio": float(s_all.mean() / s_non.mean()),
                    }
                )
    pd.DataFrame(inf_rows).to_csv(out_dir / "covid_scale_inflation.csv", index=False)

    targets = [
        ("australia_banks_monthly", "loans_aud_m"),
        ("australia_banks_monthly", "deposits_aud_m"),
        ("canada_banks_monthly", "loans_cad_k"),
        ("canada_banks_monthly", "deposits_cad_k"),
        ("canada_banks_monthly", "total_assets_cad_k"),
        ("delaware_entities_monthly", "payroll_usd"),
        ("texas_venues_monthly", "sales_usd"),
        ("us_unemployment_balances_monthly", "withdrawals_usd"),
        ("us_unemployment_balances_monthly", "balance_usd"),
    ]
    drift_rows = []
    for name, ch in targets:
        info = manifest["panels"][name]
        season = int(manifest["seasonal_lag"][info["freq"]])
        p = read_parquet_guarded(zf, info["path"])
        p["date"] = pd.to_datetime(p["date"])
        p = p[p["split"] == "test"].sort_values(["series_id", "date"])
        p["val"] = p[ch].astype(float).where(p["valid_flag"] == 0)
        series = {s: t.set_index("date")["val"] for s, t in p.groupby("series_id", observed=True)}
        wins = bench[(bench["panel"] == name) & (bench["part"] == "test")].copy()
        for col in ("context_start", "last_context_step", "last_forecast_step"):
            wins[col] = pd.to_datetime(wins[col])
        m_seas, m_last, m_drift, cov_seas, cov_drift = [], [], [], [], []
        for r in wins.itertuples():
            s = series[r.series_id].loc[r.context_start:r.last_forecast_step].to_numpy(float)
            ctx, fut = s[: r.context], s[r.context :]
            scale = np.nanmean(np.abs(ctx[season:] - ctx[:-season]))
            if not np.isfinite(scale) or scale == 0:
                continue
            filled = pd.Series(ctx).ffill().bfill().to_numpy()
            steps = np.arange(len(fut))
            mid_s = filled[-season:][steps % season]
            sp_s = np.nanquantile(ctx[season:] - ctx[:-season], LEVELS)
            sp_s = sp_s - sp_s[4]
            f_s = mid_s[:, None] + sp_s[None, :] * np.sqrt(steps // season + 1)[:, None]

            diffs1 = np.diff(ctx)
            drift = np.nanmedian(diffs1) if np.isfinite(diffs1).any() else 0.0
            mid_d = filled[-1] + drift * (steps + 1)
            sp_d = np.nanquantile(diffs1 - drift, LEVELS)
            sp_d = sp_d - sp_d[4]
            f_d = mid_d[:, None] + sp_d[None, :] * np.sqrt(steps + 1)[:, None]

            m_seas.append(float(np.nanmean(np.abs(fut - mid_s)) / scale))
            m_last.append(float(np.nanmean(np.abs(fut - filled[-1])) / scale))
            m_drift.append(float(np.nanmean(np.abs(fut - mid_d)) / scale))
            obs = np.isfinite(fut)
            cov_seas.append(float(np.mean((fut[obs] >= f_s[obs, 0]) & (fut[obs] <= f_s[obs, -1]))))
            cov_drift.append(float(np.mean((fut[obs] >= f_d[obs, 0]) & (fut[obs] <= f_d[obs, -1]))))
        drift_rows.append(
            {
                "panel": name,
                "channel": ch,
                "windows": len(m_seas),
                "seasonal_mase": float(np.mean(m_seas)),
                "last_mase": float(np.mean(m_last)),
                "drift_mase": float(np.mean(m_drift)),
                "seas_cov80": float(np.mean(cov_seas)),
                "drift_cov80": float(np.mean(cov_drift)),
            }
        )
    pd.DataFrame(drift_rows).to_csv(out_dir / "public_drift_baseline.csv", index=False)
    return {"drift_baselines": drift_rows, "n_covid_rows": len(inf_rows)}


def audit_bank_panel(zf: ZipFile, out_dir: Path) -> dict:
    """Audit train/check survival asymmetry, client_payment_cap removal, horizon ramp, and simple baselines.

    Inputs:
        zf: open build archive.
        out_dir: directory for CSV outputs.
    Returns:
        Dictionary of survival, cap-removal, and alternative baseline metrics.
    """
    tr = read_parquet_guarded(zf, "panels/mbd_clients_weekly.parquet", columns=["series_id", "date", "payments", "turnover"])
    tr_f = read_parquet_guarded(zf, "features/mbd_clients_weekly.parquet", columns=["series_id", "date", "turnover_cap99"])
    ck = read_parquet_guarded(zf, "check/mbd_clients_weekly_check.parquet", columns=["series_id", "date", "payments", "turnover"])
    ck_f = read_parquet_guarded(zf, "features/mbd_clients_weekly_check.parquet", columns=["series_id", "date", "turnover_cap99"])
    meta = read_parquet_guarded(zf, "features/mbd_clients.parquet")

    assert tr[["series_id", "date"]].equals(tr_f[["series_id", "date"]])
    assert ck[["series_id", "date"]].equals(ck_f[["series_id", "date"]])
    tr["turnover_cap99"] = tr_f["turnover_cap99"].to_numpy(float)
    ck["turnover_cap99"] = ck_f["turnover_cap99"].to_numpy(float)

    dates_ck = sorted(ck["date"].unique())

    def summarize(df: pd.DataFrame, panel_name: str) -> dict:
        piv = df.pivot(index="series_id", columns="date", values="payments").reindex(columns=dates_ck)
        m = meta[meta["panel"] == panel_name].set_index("series_id").reindex(piv.index)
        arr = piv.to_numpy(float)
        t_arr = df.pivot(index="series_id", columns="date", values="turnover").reindex(columns=dates_ck).to_numpy(float)
        t64 = t_arr[:, :64]
        dev = (t64 - t64.mean(axis=1, keepdims=True)) ** 2
        max_share = dev.max(axis=1) / np.where(dev.sum(axis=1) > 0, dev.sum(axis=1), np.nan)

        raw_sum = float(df["turnover"].sum())
        cap_sum = float(df["turnover_cap99"].sum())
        by_s = df.groupby("series_id", observed=True)[["turnover", "turnover_cap99"]].sum()
        rem_s = 1.0 - by_s["turnover_cap99"] / by_s["turnover"].where(by_s["turnover"] > 0)
        q = rem_s.quantile([0.25, 0.5, 0.75, 0.90])
        w65_96_obs = np.isfinite(arr[:, 64:96]).all(axis=1)
        return {
            "n_clients": int(len(piv)),
            "labelled_share": float(m["labelled"].mean()),
            "quiet_w33_45_pct": float(100.0 * (arr[:, 32:45].sum(axis=1) == 0).mean()),
            "quiet_w33_64_pct": float(100.0 * (arr[:, 32:64].sum(axis=1) == 0).mean()),
            "quiet_w53_64_pct": float(100.0 * (arr[:, 52:64].sum(axis=1) == 0).mean()),
            "quiet_w65_77_pct": float(100.0 * (arr[:, 64:77].sum(axis=1) == 0).mean()),
            "quiet_w65_96_pct": float(100.0 * (arr[:, 64:96].sum(axis=1)[w65_96_obs] == 0).mean()),
            "spiky_turnover_gt80pct_w1_64": float(100.0 * np.nanmean(max_share > 0.80)),
            "client_cap99_value_removed_pct": float(100.0 * (1.0 - cap_sum / raw_sum)),
            "client_cap99_series_q25_med_q75_q90_pct": [float(100.0 * v) for v in q.to_list()],
            "by_band": {
                str(band): {
                    "n": int((m["payments_per_week"] == band).sum()),
                    "labelled_share": float(m.loc[m["payments_per_week"] == band, "labelled"].mean()),
                    "quiet_w53_64_pct": float(100.0 * (arr[:, 52:64].sum(axis=1)[m["payments_per_week"].to_numpy() == band] == 0).mean()),
                    "quiet_w65_77_pct": float(100.0 * (arr[:, 64:77].sum(axis=1)[m["payments_per_week"].to_numpy() == band] == 0).mean()),
                }
                for band in ("1 to 3", "3 to 10", "10 to 30", "30 or more")
            },
        }

    ck_sorted = ck.sort_values(["series_id", "date"])
    vals_pay = ck_sorted["payments"].to_numpy(float).reshape(7049, 103)
    vals_trn = ck_sorted["turnover"].to_numpy(float).reshape(7049, 103)
    ramp_rows, alt_baselines = [], {}
    for ch, arr in (("payments", vals_pay), ("turnover", vals_trn)):
        ctx, fut = arr[:, :32], arr[:, 32:64]
        mean = ctx.mean(axis=1, keepdims=True)
        scale = np.sqrt(ctx.var(axis=1, keepdims=True, ddof=1) + 0.1)
        truth = np.arcsinh((fut - mean) / scale)
        q32 = np.quantile(ctx, LEVELS, axis=1).T
        guess32 = np.arcsinh((q32 - mean) / scale)
        miss32 = truth[:, :, None] - guess32[:, None, :]
        loss32 = 2.0 * np.maximum(LEVELS * miss32, (LEVELS - 1.0) * miss32).mean(axis=2)
        for h in range(32):
            ramp_rows.append({"channel": ch, "horizon_week": h + 1, "date": str(pd.Timestamp(dates_ck[32 + h]).date()), "loss": float(loss32[:, h].mean())})
        base_532 = float(loss32[:, 4:32].mean())
        alt_baselines[ch] = {}
        for tag, q in [
            ("naive_32w", q32),
            ("recent_16w", np.quantile(ctx[:, -16:], LEVELS, axis=1).T),
            ("recent_13w", np.quantile(ctx[:, -13:], LEVELS, axis=1).T),
            ("recent_8w", np.quantile(ctx[:, -8:], LEVELS, axis=1).T),
            ("recent_4w", np.quantile(ctx[:, -4:], LEVELS, axis=1).T),
            ("blend_32_13", 0.5 * q32 + 0.5 * np.quantile(ctx[:, -13:], LEVELS, axis=1).T),
            ("all_zeros", np.zeros_like(q32)),
        ]:
            g = np.arcsinh((np.sort(q, axis=1) - mean) / scale)
            ms = truth[:, :, None] - g[:, None, :]
            ls = 2.0 * np.maximum(LEVELS * ms, (LEVELS - 1.0) * ms).mean(axis=2)
            w532 = float(ls[:, 4:32].mean())
            alt_baselines[ch][tag] = {"w1_4": float(ls[:, :4].mean()), "w5_32": w532, "gain_5_32_pct": 100.0 * (1.0 - w532 / base_532)}

    pd.DataFrame(ramp_rows).to_csv(out_dir / "bank_check_other_weeks_by_horizon.csv", index=False)
    return {
        "train": summarize(tr, "mbd_clients_weekly"),
        "check": summarize(ck, "mbd_clients_weekly_check"),
        "alt_baselines_other_weeks": alt_baselines,
        "labelled_by_panel_all": meta.groupby("panel")["labelled"].mean().to_dict(),
    }


def audit_date_shift_nnls(zf: ZipFile, out_dir: Path) -> list[dict]:
    """Re-fit the MBD date-shift width using non-negative least squares and split-year checks.

    Tests discrete uniform kernels of half-width 11..30 (excluding multiples of 7
    where weekday columns are collinear) on daily payment counts across all 2
    years, 2021 only, and 2022 only.

    Inputs:
        zf: open build archive.
        out_dir: directory for CSV output.
    Returns:
        Best-fitting widths and coefficients for OLS vs NNLS and by year.
    """
    dt = pd.read_csv(BytesIO(zf.read("evidence/dates_daily_totals.csv")))
    dt["date"] = pd.to_datetime(dt["date"])
    dt = dt.sort_values("date").reset_index(drop=True)
    max_w = 35
    days = dt["date"]
    wd = days.dt.dayofweek.to_numpy()
    off = np.zeros(len(days), dtype=bool)
    for b, e in DAYS_OFF:
        off |= np.asarray((days >= pd.Timestamp(b)) & (days <= pd.Timestamp(e)))
    wsat = days.isin(pd.to_datetime(WORKING_SATURDAYS)).to_numpy()
    work = ((wd < 5) & ~off) | wsat
    kinds = pd.DataFrame(
        {
            "weekday_work": work & (days.dt.month.to_numpy() != 12),
            "dec_work": work & (days.dt.month.to_numpy() == 12),
            "saturday": (wd == 5) & ~wsat,
            "sunday": wd == 6,
            "holiday": (wd < 5) & off,
        },
        index=days,
        dtype=float,
    )
    y_all = dt["payments"].to_numpy(float)
    d_mid = days.iloc[max_w:-max_w].reset_index(drop=True)
    y_mid = y_all[max_w:-max_w]

    rows = []
    for period_name, mask in [
        ("all_2021_2022", np.ones(len(d_mid), dtype=bool)),
        ("year_2021", (d_mid.dt.year == 2021).to_numpy()),
        ("year_2022", (d_mid.dt.year == 2022).to_numpy()),
    ]:
        yv = y_mid[mask]
        sst = float(((yv - yv.mean()) ** 2).sum())
        for w in range(11, 31):
            win = 2 * w + 1
            if win % 7 == 0:
                continue
            sh = (kinds.rolling(win, center=True).sum() / win).to_numpy()[max_w:-max_w][mask]
            # Linear trend term keeps NNLS interpretable without absorbing day-type weights.
            t = np.linspace(0.0, 1.0, len(yv))
            t_pos, t_neg = t, 1.0 - t
            x_ols = np.column_stack([sh, np.vander(np.linspace(-1, 1, len(yv)), 4, increasing=True)[:, 1:]])
            coef_ols = np.linalg.lstsq(x_ols, yv, rcond=None)[0]
            r2_ols = 1.0 - float(((yv - x_ols @ coef_ols) ** 2).sum()) / sst
            # NNLS on 5 day-type shares * mean level + linear drift terms (>=0).
            x_nn = np.column_stack([sh, t_pos * sh.sum(axis=1), t_neg * sh.sum(axis=1)])
            coef_nn, _ = nnls(x_nn, yv)
            r2_nn = 1.0 - float(((yv - x_nn @ coef_nn) ** 2).sum()) / sst
            rows.append(
                {
                    "period": period_name,
                    "half_width": w,
                    "window": win,
                    "r2_ols_cubic": r2_ols,
                    "ols_sat_rel": float(coef_ols[2] / coef_ols[0]) if coef_ols[0] else np.nan,
                    "ols_sun_rel": float(coef_ols[3] / coef_ols[0]) if coef_ols[0] else np.nan,
                    "ols_hol_rel": float(coef_ols[4] / coef_ols[0]) if coef_ols[0] else np.nan,
                    "r2_nnls_linear": r2_nn,
                    "nnls_sat_rel": float(coef_nn[2] / coef_nn[0]) if coef_nn[0] else np.nan,
                    "nnls_sun_rel": float(coef_nn[3] / coef_nn[0]) if coef_nn[0] else np.nan,
                    "nnls_hol_rel": float(coef_nn[4] / coef_nn[0]) if coef_nn[0] else np.nan,
                    "nnls_dec_rel": float(coef_nn[1] / coef_nn[0]) if coef_nn[0] else np.nan,
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "date_shift_nnls_by_year.csv", index=False)
    best = []
    for p_name, sub in df.groupby("period"):
        bo = sub.loc[sub["r2_ols_cubic"].idxmax()]
        bn = sub.loc[sub["r2_nnls_linear"].idxmax()]
        best.append(
            {
                "period": p_name,
                "best_ols_width": int(bo["half_width"]),
                "best_ols_r2": float(bo["r2_ols_cubic"]),
                "best_ols_sat_rel": float(bo["ols_sat_rel"]),
                "best_nnls_width": int(bn["half_width"]),
                "best_nnls_r2": float(bn["r2_nnls_linear"]),
                "best_nnls_sat_rel": float(bn["nnls_sat_rel"]),
                "best_nnls_sun_rel": float(bn["nnls_sun_rel"]),
                "best_nnls_hol_rel": float(bn["nnls_hol_rel"]),
                "best_nnls_dec_rel": float(bn["nnls_dec_rel"]),
            }
        )
    return best


def audit_dialogue_topic01(zf: ZipFile) -> dict:
    """Compute aggregate statistics for dialogue topic_01 without storing client records.

    Inputs:
        zf: open build archive.
    Returns:
        Summary of variance shares, missingness, and correlation of topic_01 with
        dialogue count and labelled status.
    """
    topics_ev = pd.read_csv(BytesIO(zf.read("evidence/dialogue_topics.csv")))
    dw = read_parquet_guarded(zf, "all_clients/dialogues_weekly.parquet", columns=["series_id", "date", "dialogues", "topic_01"])
    clients = read_parquet_guarded(zf, "all_clients/clients.parquet", columns=["series_id", "labelled"])
    merged = dw.merge(clients, on="series_id", how="left", validate="many_to_one")
    t1 = merged["topic_01"].astype(float)
    dlog = np.log1p(merged["dialogues"].astype(float))
    valid = np.isfinite(t1)
    by_yr = merged.loc[valid].assign(year=pd.to_datetime(merged.loc[valid, "date"]).dt.year).groupby("year")["topic_01"].agg(["count", "mean", "std"])
    by_lab = merged.loc[valid].groupby("labelled")["topic_01"].agg(["count", "mean", "std"])
    return {
        "topic_01_var_share": float(topics_ev.loc[0, "share_of_variance"]),
        "topics_02_to_16_var_share": float(topics_ev.loc[1:, "share_of_variance"].sum()),
        "rows_total": int(len(merged)),
        "topic_01_valid_rows": int(valid.sum()),
        "topic_01_mean": float(t1[valid].mean()),
        "topic_01_std": float(t1[valid].std()),
        "topic_01_corr_log_dialogues": float(np.corrcoef(t1[valid], dlog[valid])[0, 1]),
        "topic_01_corr_labelled": float(np.corrcoef(t1[valid], merged.loc[valid, "labelled"].astype(float))[0, 1]),
        "by_year": by_yr.to_dict(orient="index"),
        "by_labelled": {str(k): v for k, v in by_lab.to_dict(orient="index").items()},
    }


def audit_field_tests_and_cutoffs(zf: ZipFile, manifest: dict) -> dict:
    """Summarize field_tests.csv placebo pass rates and strict_train_end_date gaps.

    Inputs:
        zf: open build archive.
        manifest: parsed manifest dictionary.
    Returns:
        Dictionary of field-screen counts and panels whose train_end exceeds strict_train_end_date.
    """
    ft = pd.read_csv(BytesIO(zf.read("evidence/field_tests.csv")))
    passed = ft["passed"].astype(str).str.lower().eq("true")
    copied = ft["copy_passed"].astype(str).str.lower().eq("true")
    non_empty = ft["gain"].notna()
    pc = ft.loc[passed].groupby(["panel", "field"]).size()

    strict_gaps = []
    for name, info in manifest["panels"].items():
        if info["collection"] != "public_records":
            continue
        p = read_parquet_guarded(zf, info["path"], columns=["split", "date"])
        tr_max = pd.to_datetime(p.loc[p["split"] == "train", "date"]).max()
        s_end = pd.Timestamp(info["strict_train_end_date"])
        if tr_max > s_end:
            strict_gaps.append({"panel": name, "train_max": str(tr_max.date()), "strict_end": str(s_end.date()), "gap_days": int((tr_max - s_end).days)})

    return {
        "total_tests": int(len(ft)),
        "non_empty_tests": int(non_empty.sum()),
        "unique_panel_fields": int(ft.groupby(["panel", "field"]).ngroups),
        "real_passed_tests": int(passed.sum()),
        "real_passed_fields": int(ft.loc[passed].groupby(["panel", "field"]).ngroups),
        "placebo_passed_tests": int(copied.sum()),
        "placebo_passed_fields": int(ft.loc[copied].groupby(["panel", "field"]).ngroups),
        "real_passed_with_gain_lt_0p5pct": int((ft.loc[passed, "gain"] < 0.005).sum()),
        "fields_passing_exactly_one_test": int((pc == 1).sum()),
        "strict_train_end_gaps": strict_gaps,
    }


def main() -> None:
    """Execute the full pre-publication local audit and write aggregate outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-zip", type=Path, required=True, help="Path to frozen v1 notebook_outputs.zip")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for aggregate results")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    with ZipFile(args.build_zip) as zf:
        manifest_bytes = zf.read("manifest.json")
        manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
        if manifest_sha != EXPECTED_MANIFEST_SHA256:
            raise ValueError(f"Unexpected manifest SHA-256: {manifest_sha}")
        manifest = json.loads(manifest_bytes)
        bench = pd.read_csv(BytesIO(zf.read("benchmark.csv")))

        summary = {
            "manifest_sha256": manifest_sha,
            "versions": {
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "pyarrow": pa.__version__,
            },
            "sealed_panels_excluded": list(SEALED_PANELS),
            "delaware_payroll": audit_delaware_payroll(zf, manifest, bench, args.out_dir),
            "calendar_fields": audit_calendar_fields(zf, manifest, bench, args.out_dir),
            "split_peers_and_sba": audit_split_peers_and_sba(zf, manifest, bench, args.out_dir),
            "covid_and_drift": audit_covid_and_drift_baselines(zf, manifest, bench, args.out_dir),
            "bank_panel": audit_bank_panel(zf, args.out_dir),
            "date_shift_nnls": audit_date_shift_nnls(zf, args.out_dir),
            "dialogue_topic01": audit_dialogue_topic01(zf),
            "field_tests_and_cutoffs": audit_field_tests_and_cutoffs(zf, manifest),
        }

    out_json = args.out_dir / "prepub_audit_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Record SHA-256 checksums for every file produced alongside this script.
    checksums = []
    for path in sorted(args.out_dir.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (args.out_dir / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")

    print("Pre-publication audit complete.")
    print("Bank client_payment_cap (turnover_cap99) removed:")
    print("  train:", round(summary["bank_panel"]["train"]["client_cap99_value_removed_pct"], 3), "%",
          "quartiles:", [round(x, 2) for x in summary["bank_panel"]["train"]["client_cap99_series_q25_med_q75_q90_pct"]])
    print("  check:", round(summary["bank_panel"]["check"]["client_cap99_value_removed_pct"], 3), "%",
          "quartiles:", [round(x, 2) for x in summary["bank_panel"]["check"]["client_cap99_series_q25_med_q75_q90_pct"]])
    print("Date-shift NNLS by year:", json.dumps(summary["date_shift_nnls"], indent=2))
    print("Dialogue topic_01:", json.dumps(summary["dialogue_topic01"], indent=2))
    print("Field tests & cutoffs:", json.dumps(summary["field_tests_and_cutoffs"], indent=2))


if __name__ == "__main__":
    main()
