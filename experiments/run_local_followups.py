"""Reproducible local P0/P2 follow-up analyses for Money Follows My Brother v1.0.

Reads strictly read-only from the frozen v1 build archive (`notebook_outputs.zip`)
and optional portable temporal summary CSVs, verifies the manifest SHA-256, and
blocks any read of the sealed `mbd_clients_weekly_final` and
`mbd_clients_weekly_reserve` outcome panels. Outputs aggregate CSV/JSON tables
only (no row-level records and no client identifiers).

Analyses included:
1. Monthly field stability re-run (all 19 comparisons) comparing the original
   audit specification against differenced calendar lags, month-of-year dummies,
   and paired calendar lags.
2. Date-shift kernel robustness comparing uniform, triangular, Hann, and
   truncated Gaussian kernels on daily payments, uncapped money, Winsorized
   money, and log(money), plus a centering shift sweep at half_width=20.
3. Public-record scale sensitivity across all 39 test panel-channel tasks
   (v1 seasonal MASE vs. non-COVID, post-COVID, median-diff MASE, and
   scale-free relative skill vs. seasonal naive) plus `same_money` group
   leave-one-out checks.
4. Bank check-panel (`mbd_clients_weekly_check`) matched-survival splits,
   sub-horizon curves across late 2021 and Feb-Mar 2022, robust-scale metrics,
   causal cap/spike stratification, and strict vs. inclusive 80% coverage.

Run with Python 3.12+ and numpy, pandas, pyarrow, and scipy installed:
    python3 run_local_followups.py \\
        --build-zip ../notebook_runs/money_follows_my_brother_build_v1_run_26-12-2026/notebook_outputs.zip \\
        --temporal-dir ../money_follows_my_brother_timeseries_v1 \\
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
import scipy
from scipy.optimize import nnls

LEVELS = np.arange(1, 10) / 10
EXPECTED_MANIFEST_SHA256 = "36bbf3e450b3e1c8b4658a7b990657f4220ab9e0fee6c7050b1bae83d00ffa1f"
SEALED_PANELS = ("mbd_clients_weekly_final", "mbd_clients_weekly_reserve")

# Holiday calendar matching build notebook cell 122 / BANK_DATES.md.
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

# Reference values copied from methods audit paired_field_tests.csv /
# timeseries diagnostics cell 15 to verify exact reproduction of Spec A.
FIELD_REF = [
    ("texas_venues_monthly", "area_growth_1m", 1, 459, 371, 0.31062819816244486, 0.2958672056021452),
    ("texas_city_tax_monthly", "sales_weekend_days", 1, 156, 33, 0.14072939951458086, 0.14587505910178764),
    ("texas_city_tax_monthly", "sales_friday_saturday_days", 1, 156, 33, 0.14072939951458086, 0.1427459721305841),
    ("texas_city_tax_monthly", "tax_rate_change_12m", 1, 156, 33, 0.13971355171948965, 0.13902182248204034),
    ("texas_city_tax_monthly", "county_growth_12m", 1, 136, 19, 0.15766019809145704, 0.15685377188802596),
    ("texas_county_tax_monthly", "sales_weekend_days", 1, 17, 17, 0.2610977548883832, 0.2665931933585278),
    ("texas_county_tax_monthly", "sales_friday_saturday_days", 6, 17, 17, 0.10737361442468009, 0.10771473639638966),
    ("texas_county_tax_monthly", "growth_breadth", 1, 17, 17, 0.2610977548883832, 0.2554398240574594),
    ("delaware_entities_monthly", "paydays", 1, 11, 11, 0.029385029380990645, 0.1039470395412354),
    ("delaware_entities_monthly", "payroll_per_payday_growth_12m", 1, 11, 11, 0.029803318762208177, 0.029390874851713555),
    ("delaware_entities_monthly", "vendor_to_payroll_12m", 1, 11, 11, 0.029385029380990645, 0.02938276878089805),
    ("us_unemployment_balances_monthly", "coverage", 6, 8, 8, 0.4265068470742575, 0.39678098492428737),
    ("us_unemployment_balances_monthly", "other_flows", 6, 8, 8, 0.4265068470742575, 0.42692092714179114),
    ("sba_credit_events_monthly", "at_risk_growth_12m", 6, 7, 7, 0.3809510541893806, 0.3834358955189738),
    ("sba_credit_events_monthly", "loss_rate_12m", 6, 7, 7, 0.3809510541893806, 0.38820662090115976),
    ("sba_credit_events_monthly", "repaid_rate_12m", 6, 7, 7, 0.1726609321974435, 0.16256203203013933),
    ("sba_credit_rates_monthly", "loss_rate_12m", 6, 7, 7, 0.3185945970209431, 0.34175753190236924),
    ("sba_credit_rates_monthly", "repaid_rate_12m", 6, 7, 7, 0.11138238803278548, 0.09575569860986577),
    ("canada_banks_monthly", "funding_gap", 1, 4, 4, 0.019721053054565906, 0.01950898471514737),
]


def read_parquet_guarded(zf: ZipFile, member: str, columns: list[str] | None = None) -> pd.DataFrame:
    """Read a Parquet member from the build ZIP while blocking sealed holdouts.

    Inputs:
        zf: open ZipFile handle for the frozen v1 build archive.
        member: archive-relative path to the Parquet file.
        columns: optional list of columns to extract.
    Returns:
        DataFrame loaded from the archive member.
    """
    if any(tag in member for tag in SEALED_PANELS):
        raise RuntimeError(f"Refusing to read sealed holdout outcome file: {member}")
    return pd.read_parquet(BytesIO(zf.read(member)), columns=columns)


def locked_ridge(
    train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray, lam: float = 5.0
) -> np.ndarray:
    """Fit ridge regression with training-only standardisation and an unpenalised intercept.

    Inputs:
        train_x: training design matrix of shape (n_train, p).
        train_y: training target vector of shape (n_train,).
        test_x: evaluation design matrix of shape (n_test, p).
        lam: L2 penalty applied to standardised slopes (default 5.0, matching v1 audit).
    Returns:
        Predicted target values for test_x as a 1-D float64 array.
    """
    mean = train_x.mean(axis=0)
    scale = train_x.std(axis=0)
    scale[scale < 1e-12] = 1.0
    z = (train_x - mean) / scale
    bias = train_y.mean()
    beta = np.linalg.solve(z.T @ z + lam * np.eye(z.shape[1]), z.T @ (train_y - bias))
    return bias + ((test_x - mean) / scale) @ beta


def direction_change_table(df_specs: pd.DataFrame) -> pd.DataFrame:
    """Count sign reversals between initial and subsequent monthly gains by specification.

    Replicates the exact direction-change logic of timeseries diagnostics cell 19
    at minimum absolute gain thresholds 0.0, 0.002, 0.005, 0.01, and 0.02.

    Inputs:
        df_specs: DataFrame with columns spec, lead, initial_gain, subsequent_gain.
    Returns:
        Summary DataFrame of assessed, reversed, lost, gained, both_help, and both_hurt counts.
    """
    rows = []
    for spec, g_spec in df_specs.groupby("spec", sort=False):
        for lead_label, data in [("both", g_spec), *g_spec.groupby("lead")]:
            a = data["initial_gain"].to_numpy(float)
            b = data["subsequent_gain"].to_numpy(float)
            for tol in (0.0, 0.002, 0.005, 0.01, 0.02):
                keep = (np.minimum(np.abs(a), np.abs(b)) >= tol) & (a * b != 0) & np.isfinite(a * b)
                rows.append(
                    {
                        "spec": spec,
                        "lead": str(lead_label),
                        "min_abs_gain": tol,
                        "comparisons": int(len(data)),
                        "assessed": int(keep.sum()),
                        "reversed": int((keep & (a * b < 0)).sum()),
                        "lost": int((keep & (a > 0) & (b < 0)).sum()),
                        "gained": int((keep & (a < 0) & (b > 0)).sum()),
                        "both_help": int((keep & (a > 0) & (b > 0)).sum()),
                        "both_hurt": int((keep & (a < 0) & (b < 0)).sum()),
                    }
                )
    return pd.DataFrame(rows)


def followup_monthly_field_stability(
    zf: ZipFile, manifest: dict, bench: pd.DataFrame, temporal_dir: Path | None, out_dir: Path
) -> dict:
    """Re-run all 19 monthly field stability comparisons under five regression specifications.

    Specifications:
        - audit_no_season_raw: original audit base [level, change, seasonal] + raw field.
        - audit_no_season_diff_cal: same base + (f_{t+lead} - f_t) for known_ahead calendar fields.
        - season_raw: base + 11 target-month dummies + raw field.
        - season_diff_cal: base + 11 target-month dummies + differenced calendar field.
        - season_paired_cal: base + 11 target-month dummies + [f_{t+lead}, f_t, f_{t-1}, f_{t-12}]
          for known_ahead calendar fields.
    For past_only fields, differenced/paired calendar transforms leave the feature as f_t.

    Inputs:
        zf: open frozen v1 build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        temporal_dir: optional directory containing monthly_field_stability.csv for cross-check.
        out_dir: directory to write aggregate CSV outputs.
    Returns:
        Dictionary of reproduction checks and direction-change counts per specification.
    """
    spec_names = [
        "audit_no_season_raw",
        "audit_no_season_diff_cal",
        "season_raw",
        "season_diff_cal",
        "season_paired_cal",
    ]
    panel_cache: dict[str, pd.DataFrame] = {}
    spec_rows = []
    cal_by_date_rows = []
    max_init_ref_diff = 0.0

    for panel_name, field, lead_ref, scored_ref, owners_ref, base_ref, field_ref in FIELD_REF:
        info = manifest["panels"][panel_name]
        desc = info["fields"][field]
        channel = desc["best_gain_channel"]
        lead = int(desc["best_gain_steps_ahead"])
        kind = desc["kind"]
        if lead != lead_ref:
            raise ValueError(f"Lead mismatch for {panel_name}:{field}")

        if panel_name not in panel_cache:
            base_df = read_parquet_guarded(zf, info["path"])
            feat_df = read_parquet_guarded(zf, info["fields_file"])
            if "later_file" in info:
                base_df = pd.concat([base_df, read_parquet_guarded(zf, info["later_file"])], ignore_index=True)
                feat_df = pd.concat([feat_df, read_parquet_guarded(zf, info["later_fields_file"])], ignore_index=True)
            base_df["date"] = pd.to_datetime(base_df["date"])
            feat_df["date"] = pd.to_datetime(feat_df["date"])
            merged = base_df.merge(feat_df, on=["series_id", "date"], how="left", validate="one_to_one")
            panel_cache[panel_name] = merged.sort_values(["series_id", "date"]).reset_index(drop=True)

        frame = panel_cache[panel_name]
        wins = bench[(bench["panel"] == panel_name) & (bench["part"] == "test")].copy()
        wins["last_context_step"] = pd.to_datetime(wins["last_context_step"])
        wins["last_forecast_step"] = pd.to_datetime(wins["last_forecast_step"])
        origin0 = wins["last_context_step"].iloc[0]
        offsets = np.arange(0, 32 - lead + 1, lead)
        timetable = pd.DataFrame(
            {"date": [origin0 + pd.DateOffset(months=int(i)) for i in offsets], "offset": offsets}
        )

        group = frame["series_id"]
        y = frame[channel].astype(float).where(frame["valid_flag"] == 0)
        level = np.sign(y) * np.log1p(y.abs())
        lag = level.groupby(group, observed=True)
        feat_raw = frame[field].astype(float)
        fg = feat_raw.groupby(group, observed=True)
        end_split = frame["split"].groupby(group, observed=True).shift(-lead)
        end_date = frame["date"].groupby(group, observed=True).shift(-lead)
        target_month = end_date.dt.month

        table = pd.DataFrame(
            {
                "series_id": group,
                "date": frame["date"],
                "end_date": end_date,
                "level": level,
                "change": level - lag.shift(1),
                "seasonal": level - lag.shift(12),
                "target": lag.shift(-lead) - level,
                "f_curr": feat_raw,
                "f_next": fg.shift(-lead),
                "f_lag1": fg.shift(1),
                "f_lag12": fg.shift(12),
            }
        )
        table["f_diff"] = table["f_next"] - table["f_curr"]
        for m in range(2, 13):
            table[f"m_{m}"] = (target_month == m).astype(float)

        season_cols = [f"m_{m}" for m in range(2, 13)]
        base_noseas = ["level", "change", "seasonal"]
        base_seas = base_noseas + season_cols

        if kind == "known_ahead":
            spec_defs = {
                "audit_no_season_raw": (base_noseas, ["f_next"]),
                "audit_no_season_diff_cal": (base_noseas, ["f_diff"]),
                "season_raw": (base_seas, ["f_next"]),
                "season_diff_cal": (base_seas, ["f_diff"]),
                "season_paired_cal": (base_seas, ["f_next", "f_curr", "f_lag1", "f_lag12"]),
            }
        elif kind == "past_only":
            spec_defs = {
                "audit_no_season_raw": (base_noseas, ["f_curr"]),
                "audit_no_season_diff_cal": (base_noseas, ["f_curr"]),
                "season_raw": (base_seas, ["f_curr"]),
                "season_diff_cal": (base_seas, ["f_curr"]),
                "season_paired_cal": (base_seas, ["f_curr"]),
            }
        else:
            raise ValueError(f"Unsupported field kind: {kind}")

        # Use a common finite mask per (panel, field) so all five specs score the exact same rows.
        all_needed = sorted({c for b, e in spec_defs.values() for c in b + e} | {"target"})
        complete = np.isfinite(table[all_needed].to_numpy(float)).all(axis=1)
        cut = pd.Timestamp(info["train_end_date"])
        train_df = table.loc[complete & frame["split"].eq("train") & end_split.eq("train") & (table["end_date"] <= cut)]
        test_sel = table.loc[complete & frame["split"].eq("test") & end_split.eq("test") & table["date"].isin(timetable["date"])]
        test_df = test_sel.merge(wins[["series_id", "owner", "last_forecast_step"]], on="series_id", validate="many_to_one")
        test_df = test_df.merge(timetable, on="date", validate="many_to_one")
        test_df = test_df.loc[test_df["end_date"] <= test_df["last_forecast_step"]].copy()

        y_train = train_df["target"].to_numpy(float)
        y_test = test_df["target"].to_numpy(float)

        for spec in spec_names:
            bcols, ecols = spec_defs[spec]
            xb_tr, xb_te = train_df[bcols].to_numpy(float), test_df[bcols].to_numpy(float)
            xf_tr, xf_te = train_df[bcols + ecols].to_numpy(float), test_df[bcols + ecols].to_numpy(float)
            pred_b = locked_ridge(xb_tr, y_train, xb_te)
            pred_f = locked_ridge(xf_tr, y_train, xf_te)

            scored = test_df[["offset", "date", "end_date", "owner"]].copy()
            scored["base_err"] = np.abs(y_test - pred_b)
            scored["field_err"] = np.abs(y_test - pred_f)
            by_off_owner = scored.groupby(["offset", "date", "end_date", "owner"], as_index=False)[["base_err", "field_err"]].mean()
            by_off = by_off_owner.groupby(["offset", "date", "end_date"], as_index=False)[["base_err", "field_err"]].mean()
            by_off["gain"] = 1.0 - by_off["field_err"] / by_off["base_err"]

            init_row = by_off.loc[by_off["offset"] == 0].iloc[0]
            sub = by_off.loc[by_off["offset"] > 0]
            init_scored = int((scored["offset"] == 0).sum())
            init_owners = int(scored.loc[scored["offset"] == 0, "owner"].nunique())

            if spec == "audit_no_season_raw":
                d_base = abs(float(init_row["base_err"]) - base_ref)
                d_field = abs(float(init_row["field_err"]) - field_ref)
                max_init_ref_diff = max(max_init_ref_diff, d_base, d_field)
                if d_base > 1e-10 or d_field > 1e-10:
                    raise RuntimeError(
                        f"Spec A failed reference match for {panel_name}:{field}: "
                        f"base={init_row['base_err']} vs {base_ref}, field={init_row['field_err']} vs {field_ref}"
                    )

            spec_rows.append(
                {
                    "panel": panel_name,
                    "field": field,
                    "channel": channel,
                    "lead": lead,
                    "kind": kind,
                    "spec": spec,
                    "train_rows": int(len(train_df)),
                    "initial_scored": init_scored,
                    "initial_owners": init_owners,
                    "initial_base_mae": float(init_row["base_err"]),
                    "initial_field_mae": float(init_row["field_err"]),
                    "initial_gain": float(init_row["gain"]),
                    "subsequent_origins": int(len(sub)),
                    "subsequent_base_mae": float(sub["base_err"].mean()),
                    "subsequent_field_mae": float(sub["field_err"].mean()),
                    "subsequent_gain": float(1.0 - sub["field_err"].mean() / sub["base_err"].mean()),
                    "subsequent_origins_improved": int((sub["field_err"] < sub["base_err"]).sum()),
                    "ref_scored": scored_ref,
                    "ref_owners": owners_ref,
                }
            )

            if kind == "known_ahead":
                for r in by_off.itertuples():
                    cal_by_date_rows.append(
                        {
                            "panel": panel_name,
                            "field": field,
                            "channel": channel,
                            "lead": lead,
                            "spec": spec,
                            "offset": int(r.offset),
                            "origin_date": str(r.date.date()),
                            "target_date": str(r.end_date.date()),
                            "base_mae": float(r.base_err),
                            "field_mae": float(r.field_err),
                            "gain": float(r.gain),
                        }
                    )

    df_specs = pd.DataFrame(spec_rows)
    df_specs.to_csv(out_dir / "monthly_field_stability_specs.csv", index=False)
    df_dc = direction_change_table(df_specs)
    df_dc.to_csv(out_dir / "monthly_direction_changes_specs.csv", index=False)
    pd.DataFrame(cal_by_date_rows).to_csv(out_dir / "monthly_calendar_by_date_specs.csv", index=False)

    # Cross-check Spec A subsequent gains against portable timeseries_v1 output when provided.
    max_sub_ref_diff = None
    if temporal_dir is not None and (temporal_dir / "monthly_field_stability.csv").exists():
        mfs = pd.read_csv(temporal_dir / "monthly_field_stability.csv")
        spec_a = df_specs[df_specs["spec"] == "audit_no_season_raw"]
        chk = spec_a.merge(mfs[["panel", "field", "later_gain", "later_base_mae", "later_field_mae"]], on=["panel", "field"])
        max_sub_ref_diff = float(np.max(np.abs(chk["subsequent_gain"] - chk["later_gain"])))

    # Summarize known_ahead comparisons and direction-change counts at min_abs_gain=0 and 0.005.
    dc_summary = {}
    for spec in spec_names:
        sub0 = df_dc[(df_dc["spec"] == spec) & (df_dc["lead"] == "both") & (df_dc["min_abs_gain"] == 0.0)].iloc[0]
        sub05 = df_dc[(df_dc["spec"] == spec) & (df_dc["lead"] == "both") & (df_dc["min_abs_gain"] == 0.005)].iloc[0]
        dc_summary[spec] = {
            "tol_0": {k: int(sub0[k]) for k in ("assessed", "reversed", "lost", "gained", "both_help", "both_hurt")},
            "tol_0p005": {k: int(sub05[k]) for k in ("assessed", "reversed", "lost", "gained", "both_help", "both_hurt")},
        }

    known_ahead_summary = (
        df_specs[df_specs["kind"] == "known_ahead"][
            ["panel", "field", "lead", "spec", "initial_base_mae", "initial_gain", "subsequent_base_mae", "subsequent_gain", "subsequent_origins_improved", "subsequent_origins"]
        ]
        .to_dict(orient="records")
    )
    # Also compute average seasonality improvement on base MAE (Spec C vs Spec A) across all 19 rows.
    piv_base = df_specs.pivot(index=["panel", "field"], columns="spec", values=["initial_base_mae", "subsequent_base_mae"])
    season_base_gain_init = 1.0 - piv_base["initial_base_mae"]["season_raw"] / piv_base["initial_base_mae"]["audit_no_season_raw"]
    season_base_gain_sub = 1.0 - piv_base["subsequent_base_mae"]["season_raw"] / piv_base["subsequent_base_mae"]["audit_no_season_raw"]

    return {
        "max_init_ref_diff_spec_a": float(max_init_ref_diff),
        "max_subsequent_gain_diff_vs_temporal_v1": max_sub_ref_diff,
        "direction_changes": dc_summary,
        "season_dummies_base_mae_gain_initial_mean": float(season_base_gain_init.mean()),
        "season_dummies_base_mae_gain_subsequent_mean": float(season_base_gain_sub.mean()),
        "season_dummies_base_improved_initial_count": int((season_base_gain_init > 0).sum()),
        "season_dummies_base_improved_subsequent_count": int((season_base_gain_sub > 0).sum()),
        "known_ahead_specs": known_ahead_summary,
    }


def build_kernel_weights(kernel: str, half_width: int) -> np.ndarray:
    """Build a normalised symmetric discrete smoothing kernel on [-half_width, +half_width].

    Inputs:
        kernel: one of 'uniform', 'triangular', 'hann', 'gaussian_2sigma', 'gaussian_3sigma'.
        half_width: positive integer radius w (kernel length is 2*w + 1).
    Returns:
        1-D float64 array of non-negative weights summing to 1.0.
    """
    k = np.arange(-half_width, half_width + 1, dtype=float)
    if kernel == "uniform":
        weights = np.ones_like(k)
    elif kernel == "triangular":
        weights = (half_width + 1.0) - np.abs(k)
    elif kernel == "hann":
        weights = 0.5 * (1.0 + np.cos(np.pi * k / (half_width + 1.0)))
    elif kernel == "gaussian_2sigma":
        sigma = half_width / 2.0
        weights = np.exp(-0.5 * (k / sigma) ** 2)
    elif kernel == "gaussian_3sigma":
        sigma = half_width / 3.0
        weights = np.exp(-0.5 * (k / sigma) ** 2)
    else:
        raise ValueError(f"Unknown kernel: {kernel}")
    return weights / weights.sum()


def convolve_matrix(matrix: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Apply a centred 1-D discrete kernel to every column of a 2-D matrix.

    Inputs:
        matrix: array of shape (n_days, n_features).
        weights: odd-length normalised kernel array.
    Returns:
        Convolved array of the same shape (interior indices away from boundaries are exact).
    """
    out = np.empty_like(matrix, dtype=float)
    for col in range(matrix.shape[1]):
        out[:, col] = np.convolve(matrix[:, col], weights, mode="same")
    return out


def followup_date_shift_kernels(zf: ZipFile, out_dir: Path) -> dict:
    """Test symmetric smoothing kernels and centering shifts on MBD daily totals.

    Evaluates five kernels across half_width 11..30 on payments, raw uncapped
    money, Winsorized money (p95), and log(money), using both OLS with cubic
    trend and non-negative least squares (NNLS) with linear drift. Also runs a
    shift sweep (-10..+10 days) for uniform half_width=20.

    Inputs:
        zf: open frozen v1 build archive.
        out_dir: directory for aggregate CSV outputs.
    Returns:
        Dictionary of best width/R^2 per target/period/kernel and centering-shift check.
    """
    dt = pd.read_csv(BytesIO(zf.read("evidence/dates_daily_totals.csv")))
    dt["date"] = pd.to_datetime(dt["date"])
    dt = dt.sort_values("date").reset_index(drop=True)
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
        dtype=float,
    ).to_numpy()

    money = dt["money"].to_numpy(float)
    p95 = float(np.quantile(money, 0.95))
    targets = {
        "payments": dt["payments"].to_numpy(float),
        "money_raw": money,
        "money_winsor95": np.minimum(money, p95),
        "log_money": np.log(money),
    }

    max_w = 35
    d_mid = days.iloc[max_w:-max_w].reset_index(drop=True)
    periods = [
        ("all_2021_2022", np.ones(len(d_mid), dtype=bool)),
        ("year_2021", (d_mid.dt.year == 2021).to_numpy()),
        ("year_2022", (d_mid.dt.year == 2022).to_numpy()),
    ]
    kernels = ["uniform", "triangular", "hann", "gaussian_2sigma", "gaussian_3sigma"]

    rows = []
    for kernel in kernels:
        for w in range(11, 31):
            win = 2 * w + 1
            if kernel == "uniform" and win % 7 == 0:
                continue
            weights = build_kernel_weights(kernel, w)
            k_idx = np.arange(-w, w + 1, dtype=float)
            k_sd = float(np.sqrt(np.sum(weights * k_idx ** 2)))
            sh_all = convolve_matrix(kinds, weights)[max_w:-max_w]

            for tname, y_all in targets.items():
                y_mid = y_all[max_w:-max_w]
                for pname, mask in periods:
                    yv = y_mid[mask]
                    sh = sh_all[mask]
                    sst = float(((yv - yv.mean()) ** 2).sum())
                    t_ols = np.linspace(-1.0, 1.0, len(yv))
                    x_ols = np.column_stack([sh, t_ols, t_ols ** 2, t_ols ** 3])
                    coef_ols = np.linalg.lstsq(x_ols, yv, rcond=None)[0]
                    r2_ols = 1.0 - float(((yv - x_ols @ coef_ols) ** 2).sum()) / sst

                    t_nn = np.linspace(0.0, 1.0, len(yv))
                    x_nn = np.column_stack([sh, t_nn * sh.sum(axis=1), (1.0 - t_nn) * sh.sum(axis=1)])
                    coef_nn, _ = nnls(x_nn, yv)
                    r2_nn = 1.0 - float(((yv - x_nn @ coef_nn) ** 2).sum()) / sst

                    # Keep log_money relative coefficients in exponentiated ratio space where relevant,
                    # and store plain coefficient ratios for direct comparison.
                    rows.append(
                        {
                            "target": tname,
                            "period": pname,
                            "kernel": kernel,
                            "half_width": w,
                            "window": win,
                            "kernel_sd_days": k_sd,
                            "r2_ols_cubic": r2_ols,
                            "r2_nnls_linear": r2_nn,
                            "ols_sat_rel": float(coef_ols[2] / coef_ols[0]) if coef_ols[0] else np.nan,
                            "nnls_sat_rel": float(coef_nn[2] / coef_nn[0]) if coef_nn[0] else np.nan,
                            "nnls_sun_rel": float(coef_nn[3] / coef_nn[0]) if coef_nn[0] else np.nan,
                            "nnls_hol_rel": float(coef_nn[4] / coef_nn[0]) if coef_nn[0] else np.nan,
                            "nnls_dec_rel": float(coef_nn[1] / coef_nn[0]) if coef_nn[0] else np.nan,
                        }
                    )

    df_k = pd.DataFrame(rows)
    df_k.to_csv(out_dir / "date_shift_kernels.csv", index=False)

    best_rows = []
    for (tname, pname, kernel), sub in df_k.groupby(["target", "period", "kernel"], sort=False):
        bo = sub.loc[sub["r2_ols_cubic"].idxmax()]
        bn = sub.loc[sub["r2_nnls_linear"].idxmax()]
        best_rows.append(
            {
                "target": tname,
                "period": pname,
                "kernel": kernel,
                "best_ols_w": int(bo["half_width"]),
                "best_ols_sd_days": float(bo["kernel_sd_days"]),
                "best_ols_r2": float(bo["r2_ols_cubic"]),
                "best_nnls_w": int(bn["half_width"]),
                "best_nnls_sd_days": float(bn["kernel_sd_days"]),
                "best_nnls_r2": float(bn["r2_nnls_linear"]),
                "nnls_sat_rel": float(bn["nnls_sat_rel"]),
                "nnls_sun_rel": float(bn["nnls_sun_rel"]),
                "nnls_hol_rel": float(bn["nnls_hol_rel"]),
                "nnls_dec_rel": float(bn["nnls_dec_rel"]),
            }
        )
    df_best = pd.DataFrame(best_rows)
    df_best.to_csv(out_dir / "date_shift_kernels_best.csv", index=False)

    # Centering check: shift uniform(w=20) kernel by -10..+10 days relative to date t.
    # Shift > 0 means smoothing window looks toward future dates (post-event lag).
    w20 = build_kernel_weights("uniform", 20)
    sh20 = convolve_matrix(kinds, w20)
    shift_rows = []
    for tname in ("payments", "money_winsor95", "log_money"):
        yv = targets[tname][max_w:-max_w]
        sst = float(((yv - yv.mean()) ** 2).sum())
        t_nn = np.linspace(0.0, 1.0, len(yv))
        for shift in (-10, -5, -3, -2, -1, 0, 1, 2, 3, 5, 10):
            # sh_shifted[i] uses convolution centered at i + shift.
            sh = sh20[max_w + shift : len(days) - max_w + shift]
            x_nn = np.column_stack([sh, t_nn * sh.sum(axis=1), (1.0 - t_nn) * sh.sum(axis=1)])
            coef_nn, _ = nnls(x_nn, yv)
            r2_nn = 1.0 - float(((yv - x_nn @ coef_nn) ** 2).sum()) / sst
            t_ols = np.linspace(-1.0, 1.0, len(yv))
            x_ols = np.column_stack([sh, t_ols, t_ols ** 2, t_ols ** 3])
            coef_ols = np.linalg.lstsq(x_ols, yv, rcond=None)[0]
            r2_ols = 1.0 - float(((yv - x_ols @ coef_ols) ** 2).sum()) / sst
            shift_rows.append({"target": tname, "shift_days": shift, "r2_ols_cubic": r2_ols, "r2_nnls_linear": r2_nn})
    df_shift = pd.DataFrame(shift_rows)
    df_shift.to_csv(out_dir / "date_shift_centering.csv", index=False)

    return {
        "money_max_over_median": float(money.max() / np.median(money)),
        "money_p95": p95,
        "money_days_clipped_p95": int((money > p95).sum()),
        "best_all_payments": df_best[(df_best["target"] == "payments") & (df_best["period"] == "all_2021_2022")].to_dict(orient="records"),
        "best_all_money_winsor95": df_best[(df_best["target"] == "money_winsor95") & (df_best["period"] == "all_2021_2022")].to_dict(orient="records"),
        "best_all_log_money": df_best[(df_best["target"] == "log_money") & (df_best["period"] == "all_2021_2022")].to_dict(orient="records"),
        "best_all_money_raw": df_best[(df_best["target"] == "money_raw") & (df_best["period"] == "all_2021_2022")].to_dict(orient="records"),
        "centering_payments_best_nnls_shift": int(df_shift[df_shift["target"] == "payments"].loc[df_shift[df_shift["target"] == "payments"]["r2_nnls_linear"].idxmax(), "shift_days"]),
        "centering_payments_best_ols_shift": int(df_shift[df_shift["target"] == "payments"].loc[df_shift[df_shift["target"] == "payments"]["r2_ols_cubic"].idxmax(), "shift_days"]),
    }


def pinball_loss_2x(truth: np.ndarray, guess_sorted: np.ndarray) -> np.ndarray:
    """Compute twice the mean pinball (quantile) loss over LEVELS 0.1..0.9.

    Inputs:
        truth: observed array of shape (...).
        guess_sorted: sorted quantile forecasts of shape (..., 9).
    Returns:
        Array of shape (...) with 2 * mean quantile loss.
    """
    miss = truth[..., None] - guess_sorted
    return 2.0 * np.maximum(LEVELS * miss, (LEVELS - 1.0) * miss).mean(axis=-1)


def followup_public_scale_sensitivity(
    zf: ZipFile, manifest: dict, bench: pd.DataFrame, temporal_dir: Path | None, out_dir: Path
) -> dict:
    """Evaluate all 39 public test panel-channel tasks under four MASE scales and relative skill.

    Compares seasonal naive, last value, and random walk with median context drift
    under v1 full-context seasonal MASE, non-COVID seasonal MASE (excluding
    2020-03..2022-03 target dates), post-COVID seasonal MASE (target dates >= 2022-04),
    median seasonal-diff MASE, and scale-free owner-mean MAE ratio vs seasonal naive.

    Inputs:
        zf: open frozen v1 build archive.
        manifest: parsed manifest dictionary.
        bench: benchmark.csv DataFrame.
        temporal_dir: optional directory with training_structure_vs_test.csv for cross-check.
        out_dir: directory for aggregate CSV outputs.
    Returns:
        Dictionary of cross-checks and `same_money` group-weighted summaries.
    """
    covid_start, covid_end = pd.Timestamp("2020-03-01"), pd.Timestamp("2022-03-31")
    post_start = pd.Timestamp("2022-04-01")
    group_of = {panel: grp for grp, names in manifest["same_money"].items() for panel in names}

    rows = []
    owner_frames = []
    for panel_name, info in manifest["panels"].items():
        if info["collection"] != "public_records" or info["role"] == "train_only":
            continue
        wins = bench[(bench["panel"] == panel_name) & (bench["part"] == "test")].copy()
        if wins.empty:
            continue
        for col in ("context_start", "last_context_step", "last_forecast_step"):
            wins[col] = pd.to_datetime(wins[col])
        season = int(manifest["seasonal_lag"][info["freq"]])
        p = read_parquet_guarded(zf, info["path"])
        p["date"] = pd.to_datetime(p["date"])
        p = p[p["split"] == "test"].sort_values(["series_id", "date"])

        for ch in info["channels"]:
            p["val"] = p[ch].astype(float).where(p["valid_flag"] == 0)
            series_map = {sid: grp.set_index("date")["val"] for sid, grp in p.groupby("series_id", observed=True)}

            rec_list = []
            n_post_ok = 0
            n_noncov_ok = 0
            n_med_ok = 0
            covid_fracs = []
            for r in wins.itertuples():
                s_ser = series_map[r.series_id].loc[r.context_start : r.last_forecast_step]
                dates = s_ser.index
                s = s_ser.to_numpy(float)
                ctx, fut = s[: r.context], s[r.context :]
                ctx_diff_dates = dates[season : r.context]
                diffs_s = ctx[season:] - ctx[:-season]
                abs_s = np.abs(diffs_s)

                scale_v1 = float(np.nanmean(abs_s)) if np.isfinite(abs_s).any() else np.nan
                if not np.isfinite(scale_v1) or scale_v1 <= 0:
                    continue

                is_cov = np.asarray((ctx_diff_dates >= covid_start) & (ctx_diff_dates <= covid_end))
                is_post = np.asarray(ctx_diff_dates >= post_start)
                valid_s = np.isfinite(abs_s)
                if valid_s.any():
                    covid_fracs.append(float(is_cov[valid_s].mean()))

                noncov_vals = abs_s[valid_s & ~is_cov]
                scale_noncov = float(noncov_vals.mean()) if len(noncov_vals) >= season and noncov_vals.mean() > 0 else np.nan
                post_vals = abs_s[valid_s & is_post]
                scale_post = float(post_vals.mean()) if len(post_vals) >= season and post_vals.mean() > 0 else np.nan
                med_val = float(np.median(abs_s[valid_s])) if valid_s.any() else np.nan
                scale_med = med_val if (np.isfinite(med_val) and med_val > 0) else np.nan

                n_noncov_ok += int(np.isfinite(scale_noncov))
                n_post_ok += int(np.isfinite(scale_post))
                n_med_ok += int(np.isfinite(scale_med))

                filled = pd.Series(ctx).ffill().bfill().to_numpy(float)
                steps = np.arange(len(fut))
                # Seasonal naive (exact match to money_records.py)
                mid_s = filled[-season:][steps % season]
                sp_s = np.nanquantile(diffs_s, LEVELS)
                sp_s = sp_s - sp_s[4]
                f_s = mid_s[:, None] + sp_s[None, :] * np.sqrt(steps // season + 1)[:, None]

                # Last value (RW without drift)
                diffs1 = np.diff(ctx)
                mid_l = np.full(len(fut), filled[-1], dtype=float)
                sp_l = np.nanquantile(diffs1, LEVELS) if np.isfinite(diffs1).any() else np.zeros(len(LEVELS))
                sp_l = sp_l - sp_l[4]
                f_l = mid_l[:, None] + sp_l[None, :] * np.sqrt(steps + 1)[:, None]

                # Random walk with median 1-step drift
                drift = float(np.nanmedian(diffs1)) if np.isfinite(diffs1).any() else 0.0
                mid_d = filled[-1] + drift * (steps + 1)
                sp_d = np.nanquantile(diffs1 - drift, LEVELS) if np.isfinite(diffs1).any() else np.zeros(len(LEVELS))
                sp_d = sp_d - sp_d[4]
                f_d = mid_d[:, None] + sp_d[None, :] * np.sqrt(steps + 1)[:, None]

                obs = np.isfinite(fut)
                if not obs.any():
                    continue
                mae_s = float(np.mean(np.abs(fut[obs] - mid_s[obs])))
                mae_l = float(np.mean(np.abs(fut[obs] - mid_l[obs])))
                mae_d = float(np.mean(np.abs(fut[obs] - mid_d[obs])))
                sql_s = float(np.mean(pinball_loss_2x(fut[obs], np.sort(f_s[obs], axis=1))) / scale_v1)
                sql_d = float(np.mean(pinball_loss_2x(fut[obs], np.sort(f_d[obs], axis=1))) / scale_v1)
                cov_s = float(np.mean((fut[obs] >= f_s[obs, 0]) & (fut[obs] <= f_s[obs, -1])))
                cov_d = float(np.mean((fut[obs] >= f_d[obs, 0]) & (fut[obs] <= f_d[obs, -1])))

                rec_list.append(
                    {
                        "panel": panel_name,
                        "channel": ch,
                        "freq": info["freq"],
                        "family": group_of[panel_name],
                        "owner": r.owner,
                        "mae_s": mae_s,
                        "mae_l": mae_l,
                        "mae_d": mae_d,
                        "mase_s_v1": mae_s / scale_v1,
                        "mase_l_v1": mae_l / scale_v1,
                        "mase_d_v1": mae_d / scale_v1,
                        "sql_s_v1": sql_s,
                        "sql_d_v1": sql_d,
                        "cov_s": cov_s,
                        "cov_d": cov_d,
                        "mase_s_noncov": mae_s / scale_noncov if np.isfinite(scale_noncov) else np.nan,
                        "mase_d_noncov": mae_d / scale_noncov if np.isfinite(scale_noncov) else np.nan,
                        "mase_s_postcov": mae_s / scale_post if np.isfinite(scale_post) else np.nan,
                        "mase_d_postcov": mae_d / scale_post if np.isfinite(scale_post) else np.nan,
                        "mase_s_med": mae_s / scale_med if np.isfinite(scale_med) else np.nan,
                        "mase_d_med": mae_d / scale_med if np.isfinite(scale_med) else np.nan,
                    }
                )

            rdf = pd.DataFrame(rec_list)
            own = rdf.groupby("owner", as_index=False).mean(numeric_only=True)
            own["panel"] = panel_name
            own["channel"] = ch
            own["freq"] = info["freq"]
            own["family"] = group_of[panel_name]
            owner_frames.append(own)

            mae_s_om = float(own["mae_s"].mean())
            rows.append(
                {
                    "panel": panel_name,
                    "channel": ch,
                    "freq": info["freq"],
                    "family": group_of[panel_name],
                    "windows": int(len(rdf)),
                    "owners": int(len(own)),
                    "mean_covid_diff_frac": float(np.mean(covid_fracs)) if covid_fracs else np.nan,
                    "n_noncov_ok": n_noncov_ok,
                    "n_postcov_ok": n_post_ok,
                    "n_med_ok": n_med_ok,
                    "seas_mase_v1_win": float(rdf["mase_s_v1"].mean()),
                    "last_mase_v1_win": float(rdf["mase_l_v1"].mean()),
                    "drift_mase_v1_win": float(rdf["mase_d_v1"].mean()),
                    "seas_sql_v1_win": float(rdf["sql_s_v1"].mean()),
                    "drift_sql_v1_win": float(rdf["sql_d_v1"].mean()),
                    "seas_cov80_win": float(rdf["cov_s"].mean()),
                    "drift_cov80_win": float(rdf["cov_d"].mean()),
                    "seas_mase_noncov_win": float(rdf["mase_s_noncov"].mean()) if n_noncov_ok else np.nan,
                    "drift_mase_noncov_win": float(rdf["mase_d_noncov"].mean()) if n_noncov_ok else np.nan,
                    "seas_mase_postcov_win": float(rdf["mase_s_postcov"].mean()) if n_post_ok else np.nan,
                    "drift_mase_postcov_win": float(rdf["mase_d_postcov"].mean()) if n_post_ok else np.nan,
                    "seas_mase_med_win": float(rdf["mase_s_med"].mean()) if n_med_ok else np.nan,
                    "drift_mase_med_win": float(rdf["mase_d_med"].mean()) if n_med_ok else np.nan,
                    "rel_last_vs_seas_owner": float(own["mae_l"].mean() / mae_s_om),
                    "rel_drift_vs_seas_owner": float(own["mae_d"].mean() / mae_s_om),
                    "rel_drift_mase_owner": float(own["mase_d_v1"].mean() / own["mase_s_v1"].mean()),
                    "rel_drift_sql_owner": float(own["sql_d_v1"].mean() / own["sql_s_v1"].mean()),
                }
            )

    df_out = pd.DataFrame(rows)
    df_out.to_csv(out_dir / "public_scale_sensitivity.csv", index=False)

    # Check exact reproduction against timeseries_v1 training_structure_vs_test.csv if provided.
    max_mase_diff = None
    max_sql_diff = None
    if temporal_dir is not None and (temporal_dir / "training_structure_vs_test.csv").exists():
        ref = pd.read_csv(temporal_dir / "training_structure_vs_test.csv")
        chk = df_out.merge(ref[["panel", "channel", "mase", "sql"]], on=["panel", "channel"])
        max_mase_diff = float(np.max(np.abs(chk["seas_mase_v1_win"] - chk["mase"])))
        max_sql_diff = float(np.max(np.abs(chk["seas_sql_v1_win"] - chk["sql"])))

    # Same-money group summaries (geometric mean of panel-level ratios, matching money_records.py:relative()).
    # Plus arithmetic group means for MASE/cov80 under leave-out subsets.
    own_all = pd.concat(owner_frames, ignore_index=True)
    panel_means = own_all.groupby(["freq", "family", "panel"], as_index=False).mean(numeric_only=True)
    grp_means = panel_means.groupby(["freq", "family"], as_index=False).mean(numeric_only=True)

    # Also compute exact money_records.py:relative() ratios for drift and last vs seasonal naive.
    grp_rows = []
    subsets = {
        "MS": [
            ("all", set()),
            ("drop_australia_banks", {"australia_banks"}),
            ("drop_delaware_payments", {"delaware_payments"}),
            ("drop_aus_and_de", {"australia_banks", "delaware_payments"}),
        ],
        "W-WED": [
            ("all", set()),
            ("drop_los_angeles_payments", {"los_angeles_payments"}),
        ],
    }
    for freq, sub_list in subsets.items():
        g_freq = grp_means[grp_means["freq"] == freq]
        pm_freq = panel_means[panel_means["freq"] == freq].copy()
        pm_freq["ratio_drift_mase"] = pm_freq["mase_d_v1"] / pm_freq["mase_s_v1"]
        pm_freq["ratio_drift_sql"] = pm_freq["sql_d_v1"] / pm_freq["sql_s_v1"]
        pm_freq["ratio_last_mase"] = pm_freq["mase_l_v1"] / pm_freq["mase_s_v1"]
        for label, drop in sub_list:
            gf = g_freq[~g_freq["family"].isin(drop)]
            pf = pm_freq[~pm_freq["family"].isin(drop)]
            geo_dm = float(np.exp(np.log(pf["ratio_drift_mase"]).groupby(pf["family"]).mean().mean()))
            geo_ds = float(np.exp(np.log(pf["ratio_drift_sql"]).groupby(pf["family"]).mean().mean()))
            geo_lm = float(np.exp(np.log(pf["ratio_last_mase"]).groupby(pf["family"]).mean().mean()))
            grp_rows.append(
                {
                    "freq": freq,
                    "subset": label,
                    "n_groups": int(len(gf)),
                    "seas_mase_v1": float(gf["mase_s_v1"].mean()),
                    "drift_mase_v1": float(gf["mase_d_v1"].mean()),
                    "seas_sql_v1": float(gf["sql_s_v1"].mean()),
                    "drift_sql_v1": float(gf["sql_d_v1"].mean()),
                    "seas_cov80": float(gf["cov_s"].mean()),
                    "drift_cov80": float(gf["cov_d"].mean()),
                    "seas_mase_noncov": float(gf["mase_s_noncov"].mean()),
                    "drift_mase_noncov": float(gf["mase_d_noncov"].mean()),
                    "seas_mase_postcov": float(gf["mase_s_postcov"].mean()),
                    "drift_mase_postcov": float(gf["mase_d_postcov"].mean()),
                    "rel_last_mase_geo": geo_lm,
                    "rel_drift_mase_geo": geo_dm,
                    "rel_drift_sql_geo": geo_ds,
                }
            )
    df_grp = pd.DataFrame(grp_rows)
    df_grp.to_csv(out_dir / "public_scale_sensitivity_groups.csv", index=False)

    return {
        "n_tasks": int(len(df_out)),
        "max_seas_mase_diff_vs_temporal_v1": max_mase_diff,
        "max_seas_sql_diff_vs_temporal_v1": max_sql_diff,
        "group_summaries": grp_rows,
    }


def _bank_metrics_block(
    ctx: np.ndarray,
    fut: np.ndarray,
    forecast: np.ndarray,
    mask: np.ndarray,
    slice_obj: slice,
) -> dict:
    """Compute official bank_score, robust-scale losses, WAPE, and coverage for a subset.

    Inputs:
        ctx: context array of shape (n_clients, n_ctx).
        fut: future array of shape (n_clients, 32).
        forecast: sorted quantile forecast of shape (n_clients, 32, 9).
        mask: boolean mask of shape (n_clients,) selecting clients to aggregate.
        slice_obj: horizon slice over the 32 forecast weeks.
    Returns:
        Dictionary of aggregate metrics for the selected subset and horizon.
    """
    c = ctx[mask]
    y = fut[mask][:, slice_obj]
    f = forecast[mask][:, slice_obj, :]
    n = int(c.shape[0])
    if n == 0:
        return {"n": 0}

    mean = c.mean(axis=1, keepdims=True)
    scale = np.sqrt(c.var(axis=1, keepdims=True, ddof=1) + 0.1)
    bs_loss = pinball_loss_2x(np.arcsinh((y - mean) / scale), np.arcsinh((f - mean[..., None]) / scale[..., None]))

    med = np.median(c, axis=1, keepdims=True)
    iqr = (np.quantile(c, 0.75, axis=1, keepdims=True) - np.quantile(c, 0.25, axis=1, keepdims=True)) / 1.349
    r_scale = np.sqrt(iqr ** 2 + 0.1)
    iqr_loss = pinball_loss_2x(np.arcsinh((y - med) / r_scale), np.arcsinh((f - med[..., None]) / r_scale[..., None]))

    log_loss = pinball_loss_2x(np.log1p(np.maximum(y, 0.0)), np.log1p(np.maximum(f, 0.0)))
    cov_inc = float(np.mean((y >= f[:, :, 0]) & (y <= f[:, :, -1])))
    cov_str = float(np.mean((y > f[:, :, 0]) & (y < f[:, :, -1])))
    y_sum = float(np.sum(np.abs(y)))
    wape = float(np.sum(np.abs(y - f[:, :, 4])) / y_sum) if y_sum > 0 else np.nan
    return {
        "n": n,
        "bank_score": float(bs_loss.mean()),
        "iqr_arcsinh": float(iqr_loss.mean()),
        "log1p_pinball": float(log_loss.mean()),
        "wape_q50": wape,
        "cov80_inclusive": cov_inc,
        "cov80_strict": cov_str,
        "cov80_tie_gap": cov_inc - cov_str,
    }


def followup_bank_check_diagnostics(zf: ZipFile, manifest: dict, out_dir: Path) -> dict:
    """Run matched-survival, sub-horizon, robust-scale, and tie-gap diagnostics on check panel.

    Reads strictly `check/mbd_clients_weekly_check.parquet` and its feature table
    (never `final` or `reserve`). Evaluates naive_32w, recent_13w, blend_32_13,
    and all_zeros on `other_weeks` (and the first three on `same_weeks_short`).

    Inputs:
        zf: open frozen v1 build archive.
        manifest: parsed manifest dictionary.
        out_dir: directory for aggregate CSV outputs.
    Returns:
        Dictionary of key bank check diagnostic summaries.
    """
    ck = read_parquet_guarded(
        zf,
        "check/mbd_clients_weekly_check.parquet",
        columns=["series_id", "date", "payments", "turnover"],
    )
    ck_f = read_parquet_guarded(
        zf,
        "features/mbd_clients_weekly_check.parquet",
        columns=["series_id", "date", "turnover_cap99"],
    )
    meta = read_parquet_guarded(zf, "features/mbd_clients.parquet")
    ck["date"] = pd.to_datetime(ck["date"])
    ck_f["date"] = pd.to_datetime(ck_f["date"])
    ck = ck.sort_values(["series_id", "date"]).reset_index(drop=True)
    ck_f = ck_f.sort_values(["series_id", "date"]).reset_index(drop=True)
    if not ck[["series_id", "date"]].equals(ck_f[["series_id", "date"]]):
        raise RuntimeError("check panel and features alignment mismatch")

    dates = pd.DatetimeIndex(sorted(ck["date"].unique()))
    series = ck["series_id"].drop_duplicates().tolist()
    n_s, n_d = len(series), len(dates)
    pay = ck["payments"].to_numpy(float).reshape(n_s, n_d)
    trn = ck["turnover"].to_numpy(float).reshape(n_s, n_d)
    cap99 = ck_f["turnover_cap99"].to_numpy(float).reshape(n_s, n_d)

    m = meta[meta["panel"] == "mbd_clients_weekly_check"].set_index("series_id").reindex(series)
    band = m["payments_per_week"].astype(str).to_numpy()
    labelled = m["labelled"].to_numpy(bool)
    active_w53_64 = pay[:, 52:64].sum(axis=1) > 0
    quiet_w53_64 = ~active_w53_64
    hits_cap99_ctx = (cap99[:, :32] < trn[:, :32] - 1e-6).any(axis=1)
    t32 = trn[:, :32]
    dev = (t32 - t32.mean(axis=1, keepdims=True)) ** 2
    spiky_ctx_trn = (dev.max(axis=1) / np.where(dev.sum(axis=1) > 0, dev.sum(axis=1), np.nan)) > 0.80
    spiky_ctx_trn = np.nan_to_num(spiky_ctx_trn, nan=False)
    p32 = pay[:, :32]
    pdev = (p32 - p32.mean(axis=1, keepdims=True)) ** 2
    spiky_ctx_pay = (pdev.max(axis=1) / np.where(pdev.sum(axis=1) > 0, pdev.sum(axis=1), np.nan)) > 0.80
    spiky_ctx_pay = np.nan_to_num(spiky_ctx_pay, nan=False)

    # Read exact window indices from manifest.
    win_map = {w["name"]: w for w in manifest["check_panels"]["mbd_clients_weekly_check"]["check_windows"]}
    (ow_c0, ow_c1), (ow_f0, ow_f1) = win_map["other_weeks"]["context_steps"], win_map["other_weeks"]["horizon_steps"]
    (sw_c0, sw_c1), (sw_f0, sw_f1) = win_map["same_weeks_short"]["context_steps"], win_map["same_weeks_short"]["horizon_steps"]

    def make_forecasts(ctx: np.ndarray, horizon: int) -> dict[str, np.ndarray]:
        q32 = np.quantile(ctx, LEVELS, axis=1).T
        q13 = np.quantile(ctx[:, -13:], LEVELS, axis=1).T
        return {
            "naive_32w": np.repeat(np.sort(q32, axis=1)[:, None, :], horizon, axis=1),
            "recent_13w": np.repeat(np.sort(q13, axis=1)[:, None, :], horizon, axis=1),
            "blend_32_13": np.repeat(np.sort(0.5 * q32 + 0.5 * q13, axis=1)[:, None, :], horizon, axis=1),
            "all_zeros": np.zeros((ctx.shape[0], horizon, len(LEVELS)), dtype=float),
        }

    # 1. Sub-horizon breakdown on other_weeks.
    horizons = [
        ("h01_04", slice(0, 4)),
        ("h05_14", slice(4, 14)),
        ("h15_19", slice(14, 19)),
        ("h05_19", slice(4, 19)),
        ("h20_26", slice(19, 26)),
        ("h27_32", slice(26, 32)),
        ("h05_32", slice(4, 32)),
    ]
    sub_subsets = {
        "all": np.ones(n_s, dtype=bool),
        "active_w53_64": active_w53_64,
        "quiet_w53_64": quiet_w53_64,
        "labelled": labelled,
        "unlabelled": ~labelled,
    }
    sub_rows = []
    for ch, arr in (("payments", pay), ("turnover", trn)):
        ctx = arr[:, ow_c0 : ow_c1 + 1]
        fut = arr[:, ow_f0 : ow_f1 + 1]
        fcsts = make_forecasts(ctx, fut.shape[1])
        for h_label, h_sl in horizons:
            d0 = str(dates[ow_f0 + h_sl.start].date())
            d1 = str(dates[ow_f0 + h_sl.stop - 1].date())
            for s_label, s_mask in sub_subsets.items():
                for m_name, f_arr in fcsts.items():
                    if s_label != "all" and m_name == "all_zeros":
                        continue
                    stats = _bank_metrics_block(ctx, fut, f_arr, s_mask, h_sl)
                    sub_rows.append(
                        {"channel": ch, "horizon": h_label, "start_date": d0, "end_date": d1, "subset": s_label, "model": m_name, **stats}
                    )
    df_sub = pd.DataFrame(sub_rows)
    df_sub.to_csv(out_dir / "bank_check_subhorizons.csv", index=False)

    # 2. Matched-survival & activity-band + causal spike/cap99 stratification (other_weeks, h05_32).
    strat_rows = []
    for ch, arr, spk in (("payments", pay, spiky_ctx_pay), ("turnover", trn, spiky_ctx_trn)):
        ctx = arr[:, ow_c0 : ow_c1 + 1]
        fut = arr[:, ow_f0 : ow_f1 + 1]
        fcsts = make_forecasts(ctx, fut.shape[1])
        iqr_zero_frac = float(
            ((np.quantile(ctx, 0.75, axis=1) - np.quantile(ctx, 0.25, axis=1)) == 0).mean()
        )
        groups = [
            ("overall", "all", np.ones(n_s, dtype=bool)),
            ("survival", "active_w53_64", active_w53_64),
            ("survival", "quiet_w53_64", quiet_w53_64),
            ("labelled", "true", labelled),
            ("labelled", "false", ~labelled),
            ("spiky_ctx", "gt_80pct", spk),
            ("spiky_ctx", "le_80pct", ~spk),
            ("hits_cap99_ctx", "true", hits_cap99_ctx),
            ("hits_cap99_ctx", "false", ~hits_cap99_ctx),
        ]
        for b in ("1 to 3", "3 to 10", "10 to 30", "30 or more"):
            groups.append(("band", b, band == b))
            groups.append(("band_active_w53_64", b, (band == b) & active_w53_64))
            groups.append(("band_quiet_w53_64", b, (band == b) & quiet_w53_64))

        for g_dim, g_val, g_mask in groups:
            for m_name in ("naive_32w", "recent_13w", "blend_32_13"):
                stats = _bank_metrics_block(ctx, fut, fcsts[m_name], g_mask, slice(4, 32))
                strat_rows.append(
                    {"channel": ch, "dimension": g_dim, "group": g_val, "model": m_name, "iqr_zero_frac_overall": iqr_zero_frac, **stats}
                )
    df_strat = pd.DataFrame(strat_rows)
    df_strat.to_csv(out_dir / "bank_check_survival_and_metrics.csv", index=False)

    # 3. Verify blend_32_13 on same_weeks_short too (comparison across 2022 period).
    sw_rows = []
    for ch, arr in (("payments", pay), ("turnover", trn)):
        ctx = arr[:, sw_c0 : sw_c1 + 1]
        fut = arr[:, sw_f0 : sw_f1 + 1]
        fcsts = make_forecasts(ctx, fut.shape[1])
        for m_name in ("naive_32w", "recent_13w", "blend_32_13"):
            s14 = _bank_metrics_block(ctx, fut, fcsts[m_name], np.ones(n_s, dtype=bool), slice(0, 4))
            s532 = _bank_metrics_block(ctx, fut, fcsts[m_name], np.ones(n_s, dtype=bool), slice(4, 32))
            sw_rows.append(
                {
                    "channel": ch,
                    "window": "same_weeks_short",
                    "model": m_name,
                    "w1_4_bank_score": s14["bank_score"],
                    "w5_32_bank_score": s532["bank_score"],
                    "w5_32_log1p_pinball": s532["log1p_pinball"],
                    "w5_32_cov80_inc": s532["cov80_inclusive"],
                    "w5_32_cov80_str": s532["cov80_strict"],
                }
            )
    pd.DataFrame(sw_rows).to_csv(out_dir / "bank_check_same_weeks_short.csv", index=False)

    return {
        "n_check_clients": n_s,
        "active_w53_64_count": int(active_w53_64.sum()),
        "quiet_w53_64_count": int(quiet_w53_64.sum()),
        "quiet_w53_64_pct": float(100.0 * quiet_w53_64.mean()),
        "hits_cap99_ctx_count": int(hits_cap99_ctx.sum()),
        "hits_cap99_ctx_pct": float(100.0 * hits_cap99_ctx.mean()),
        "spiky_ctx_turnover_count": int(spiky_ctx_trn.sum()),
        "spiky_ctx_payments_count": int(spiky_ctx_pay.sum()),
        "same_weeks_short": sw_rows,
        "naive_other_weeks_h05_32_overall": df_strat[
            (df_strat["dimension"] == "overall") & (df_strat["model"] == "naive_32w")
        ].to_dict(orient="records"),
        "naive_other_weeks_h05_32_survival": df_strat[
            (df_strat["dimension"] == "survival") & (df_strat["model"] == "naive_32w")
        ].to_dict(orient="records"),
    }


def main() -> None:
    """Execute all local P0/P2 follow-up analyses and write checksummed outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-zip", type=Path, required=True, help="Path to frozen v1 notebook_outputs.zip")
    parser.add_argument("--temporal-dir", type=Path, default=None, help="Optional path to money_follows_my_brother_timeseries_v1")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for aggregate CSV/JSON files")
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
                "scipy": scipy.__version__,
            },
            "sealed_panels_excluded": list(SEALED_PANELS),
            "monthly_field_stability": followup_monthly_field_stability(zf, manifest, bench, args.temporal_dir, args.out_dir),
            "date_shift_kernels": followup_date_shift_kernels(zf, args.out_dir),
            "public_scale_sensitivity": followup_public_scale_sensitivity(zf, manifest, bench, args.temporal_dir, args.out_dir),
            "bank_check_diagnostics": followup_bank_check_diagnostics(zf, manifest, args.out_dir),
        }

    (args.out_dir / "local_followups_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    checksums = []
    for path in sorted(args.out_dir.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (args.out_dir / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")

    print("Local P0/P2 follow-ups complete.")
    print("Monthly Spec A max init ref diff:", summary["monthly_field_stability"]["max_init_ref_diff_spec_a"])
    print("Monthly Spec A max sub gain diff:", summary["monthly_field_stability"]["max_subsequent_gain_diff_vs_temporal_v1"])
    print("Direction changes:", json.dumps(summary["monthly_field_stability"]["direction_changes"], indent=2))
    print("Public seasonal naive max MASE diff vs temporal v1:", summary["public_scale_sensitivity"]["max_seas_mase_diff_vs_temporal_v1"])
    print("Date-shift centering best shifts (payments): NNLS=",
          summary["date_shift_kernels"]["centering_payments_best_nnls_shift"],
          "OLS=", summary["date_shift_kernels"]["centering_payments_best_ols_shift"])


if __name__ == "__main__":
    main()
