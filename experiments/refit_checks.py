"""Later checks for FinSeries-74K, made on 28 and 29 December 2026, after the final model comparison.

The script runs the LightGBM code of the benchmark notebook on the frozen build and answers three questions.

1. How certain are the public gains?
2. What does the bank gain become when every fitted target lies before the first forecast week?
3. How much of that gain is lost when the fitted clients must be active up to week 64, as in the training panel?

It never opens the final or the reserve bank panel, and it changes no file of the build or the paper.

Needs numpy, pandas, pyarrow, matplotlib, scikit-learn and lightgbm 4.6. One fit takes 3 to 5 minutes on five cores.

    run() { python3 refit_checks.py --build /path/to/unpacked-build --work /path/to/new-folder "$@"; }
    run public history         also with --seed 1 and --seed 2
    run public extra           also with --seed 1 and --seed 2
    run bank recorded          and once for every other name in DESIGNS below
    run intervals              turns the saved scores into the result tables
    run selection              compares training and check clients, takes seconds

The scores of single windows and clients stay in --work. The result tables hold totals only and go to --out,
by default the folder tables/ inside --work.
"""
import argparse
import glob
import json
import os
import sys
import time
import types

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True  # leave no cache files in the frozen build
HERE = os.path.dirname(os.path.abspath(__file__))
NOTEBOOK = "money_follows_my_brother_benchmarks_v1.ipynb"
MODEL_SEED, DRAW_SEED, SUBSET_SEED = 20261226, 20261228, 20261229

# First target week and the week after the last one for each bank design, as positions from 0. The forecast starts at position 71.
# recorded and half_overlap train on the weeks that are forecast. All other designs stop before them.
# A name with half_ fits one half of the check clients and scores the other half, then swaps the halves.
# half_screen64 keeps only fitted clients that pass the activity rules of the training panel over weeks 1-64.
# half_matched keeps a random subset of the same size.
DESIGNS = {
    "recorded": (64, 103), "half_overlap": (64, 103), "half_forward": (32, 71), "forward65": (64, 71),
    "forward": (32, 71), "half_matched": (32, 71), "half_screen64": (32, 71)}
MODELS = ["seasonal", "extra", "history"]
KEYS = ["part", "freq", "family", "panel", "channel", "series_id", "last_context_step", "owner"]
COMPARISONS = [("extra", "seasonal", "extra fields vs seasonal rule"), ("history", "seasonal", "history only vs seasonal rule"),
               ("extra", "history", "extra fields vs history only")]
START = time.time()


def say(*words):
    print(*words, f"[{time.time() - START:.0f} s]", flush=True)


def gain(log_ratio):
    """Turn a log ratio of two losses into the reduction in percent."""
    return 100 * (1 - np.exp(log_ratio))


def benchmark(final, bank_panel=None):
    """Run the setup cells of the benchmark notebook with every slow model switched off, and return its names."""
    display = types.ModuleType("IPython.display")
    display.display = lambda *x, **k: None
    sys.modules.update({"IPython": types.ModuleType("IPython"), "IPython.display": display})
    with open(a.notebook) as file:
        cells = ["".join(c["source"]) for c in json.load(file)["cells"]]
    edits = [("ROOT_OVERRIDE = None", f"ROOT_OVERRIDE = {os.path.abspath(a.build)!r}"),
             ('WORK = Path("/kaggle/working")', f"WORK = Path({os.path.abspath(a.work)!r})"),
             ("FAST_SMOKE = True ", "FAST_SMOKE = False ")]
    edits += [(f"{name} = True", f"{name} = False") for name in (
        "RUN_CLASSICAL", "RUN_CHRONOS", "RUN_PATCH_TRANSFORMER", "RUN_TRAINING_MIX_ABLATION",
        "RUN_MULTIMODAL_LABELS", "ALLOW_PIP_INSTALL")]
    if not final:
        edits.append(("RUN_FINAL_EVAL = True ", "RUN_FINAL_EVAL = False "))
    setup = cells[1].replace("from __future__ import annotations", "")
    for old, new in edits:
        if old not in setup:
            raise ValueError("Unexpected notebook: " + old)
        setup = setup.replace(old, new)
    names = {"__name__": "benchmark"}
    exec(setup, names)
    exec(cells[2], names)
    if bank_panel is None:
        exec(cells[3], names)
        exec(cells[5], names)
    else:
        exec(cells[3].split("\nPUBLIC_NONNEG: dict")[0], names)
    exec(cells[7].split("\nif HAS_LIGHTGBM:")[0].replace("n_jobs=-1", "n_jobs=5"), names)
    if bank_panel:
        code = cells[9]
        first = code.index("\nt0 = time.time()\nfor wn, bw in CHECK_WINDOWS.items():")
        last = code.index("\n# Load bank training panel")
        code = (code[:first] + code[last:]).split("\nif HAS_LIGHTGBM:\n    CHECK_BRK")[0]
        code = code.replace("with_breakdowns=HAS_LIGHTGBM", "with_breakdowns=False")
        exec(code.replace('load_bank_arrays("mbd_clients_weekly", ', f'load_bank_arrays("{bank_panel}", '), names)
    return names


def public(which):
    """Refit the public model with (extra) or without (history) extra fields and save all validation and test scores."""
    g = benchmark(final=True)
    extra = which == "extra"
    name = "lgbm_with_exog" if extra else "lgbm_no_exog"
    x, y = g["sample_public_lgbm_data"](use_exog=extra, seed=a.seed)
    say("rows", x.shape)
    models = g["fit_lgbm_quantiles"](x, y, seed=a.seed)
    say("fitted")
    g["FINAL_STARTED"] = True  # opens the PUBLIC test split only
    scores = []
    for part in ("val", "test"):
        for task in g["VAL_TASKS"] if part == "val" else g["collect_public_tasks"]("test"):
            scores.append(g["score_public_task"](task, g["predict_public_lgbm"](models, task, extra), name, task["_scales"]))
            scores.append(g["score_public_task"](task, g["mr"].seasonal_naive(task), "seasonal_naive", task["_scales"]))
    scores = pd.concat(scores, ignore_index=True)
    scores.to_parquet(f"{a.work}/public_{which}_{a.seed}.parquet")
    table = g["summarize_public_scores"](scores, scores[scores.model == "seasonal_naive"])
    table = table[(table.subset == "all") & (table.model == name)]
    print(table[["model", "part", "freq", "sql", "cov80", "rel_sql_geo", "n_windows"]].round(5).to_string())
    say("done")


def activity_rules(payments, turnover):
    """Apply the rules for training clients to weeks 1-64: one payment a week on average, payments in the first four
    and the last twelve weeks, and variation in both channels."""
    payments, turnover = payments[:, :64], turnover[:, :64]
    return ((payments.mean(axis=1) >= 1) & (payments[:, :4].sum(axis=1) > 0) & (payments[:, 52:].sum(axis=1) > 0)
            & (np.ptp(payments, axis=1) > 0) & (np.ptp(turnover, axis=1) > 0))


def bank(design):
    """Fit the history-only bank model and score check clients on weeks 72-103 (25 May to 28 December 2022).

    Check clients were chosen on weeks 1-32 only, so their later weeks carry no selection."""
    halves = design.startswith("half_")
    first, last = DESIGNS[design]
    g = benchmark(final=False, bank_panel="mbd_clients_weekly_check" if halves else "mbd_clients_weekly")
    full, window = dict(g["BANK_TRAIN_ARR"]), g["CHECK_WINDOWS"]["same_weeks_short"]
    ids, scored = np.array(full["series"]), np.array(window["series"])
    half = np.random.default_rng(DRAW_SEED).permutation(len(ids)) % 2
    rows = []
    for fold in (0, 1) if halves else (None,):
        fit = half != fold if halves else np.ones(len(ids), bool)
        test = np.isin(scored, ids[~fit]) if halves else np.ones(len(scored), bool)
        if design in ("half_matched", "half_screen64"):
            pool = np.flatnonzero(fit)
            keep = pool[activity_rules(full["pay"], full["trn"])[pool]]
            if design == "half_matched":
                keep = np.random.default_rng([SUBSET_SEED, fold]).choice(pool, len(keep), replace=False)
            fit = np.isin(np.arange(len(ids)), keep)
        if set(ids[fit]) & set(scored[test]):
            raise ValueError("A client is both fitted and scored")
        g["BANK_TRAIN_ARR"].update({k: full[k][fit, :last] for k in ("pay", "trn", "obs")},
                                   dates=full["dates"][:last], series=ids[fit].tolist())
        g["BANK_MIN_TARGET_IDX"] = first
        x, y = g["sample_bank_lgbm"](a.rows or (160_000 if halves else 320_000), use_cal=False, use_brk=False)
        say(design, fold, "clients", int(fit.sum()), "targets", full["dates"][first].date(), "to",
            full["dates"][last - 1].date(), "rows", x.shape)
        models = g["fit_lgbm_quantiles"](x, y)
        say("fitted")
        forecasts = {"own past deciles": g["mr"].bank_naive(window),
                     "history model": g["predict_bank_lgbm"](models, window, False, None, None)}
        for name, forecast in forecasts.items():
            forecast = np.sort(forecast, axis=3)
            for c, channel in enumerate(window["channels"]):
                past = window["context"][:, c]
                mean, scale = past.mean(1, keepdims=True), np.sqrt(past.var(1, keepdims=True, ddof=1) + 0.1)
                loss = g["pinball_2x"](np.arcsinh((window["future"][:, c] - mean) / scale),
                                       np.arcsinh((forecast[:, c] - mean[..., None]) / scale[..., None]))[test]
                rows.append(pd.DataFrame({"model": name, "channel": channel, "client": np.flatnonzero(test),
                                          "weeks 1-4": loss[:, :4].mean(1), "weeks 5-32": loss[:, 4:].mean(1)}))
    scores = pd.concat(rows, ignore_index=True)
    scores.to_parquet(f"{a.work}/bank_{design}.parquet")
    print(scores.groupby(["channel", "model"])[["weeks 1-4", "weeks 5-32"]].mean().round(5).to_string())
    say("done")


def group_logs(rows, weight):
    """Average the scores of weighted owners in each panel, take logs and average the panels of each group.

    The number of owners cancels in every ratio, so the sums are enough."""
    panels = rows.groupby(["family", "panel"])
    cell, family = panels.ngroup().to_numpy(), panels.size().index.get_level_values(0)
    names, group = np.unique(family, return_inverse=True)
    total = np.stack([np.bincount(cell, weight * rows[m].to_numpy()) for m in MODELS], axis=1)
    logs = np.log(np.where(np.bincount(cell, weight)[:, None] > 0, total, np.nan))
    seen = ~np.isnan(logs)
    logs = np.stack([np.bincount(group, np.where(seen, logs, 0)[:, j]) / np.bincount(group, seen[:, j])
                     for j in range(len(MODELS))], axis=1)
    return pd.DataFrame(logs, index=names, columns=MODELS)


def redraw(rows, stratum, rng, draws=4000):
    """Redraw the owners of each stratum with replacement. An owner has one weight in all rows of its stratum."""
    owners = rows.groupby([stratum, "owner"])
    key, home = owners.ngroup().to_numpy(), owners.size().index.get_level_values(0).to_numpy()
    out = []
    for _ in range(draws):
        weight = np.zeros(len(home))
        for name in sorted(set(home)):
            members = np.flatnonzero(home == name)
            weight[members] = np.bincount(rng.integers(0, len(members), len(members)), minlength=len(members))
        out.append(group_logs(rows, weight[key]).to_numpy())
    return np.stack(out)


def public_tables(rng):
    """Write the public gains with intervals. The fitted models, the groups and the forecast dates stay fixed."""
    def saved(which, model, name):
        d = pd.read_parquet(f"{a.work}/public_{which}_{a.seed}.parquet").query("model == @model")
        return d[KEYS + ["sql"]].rename(columns={"sql": name})

    scores = saved("extra", "seasonal_naive", "seasonal")
    scores = scores.merge(saved("extra", "lgbm_with_exog", "extra"), on=KEYS, validate="1:1")
    scores = scores.merge(saved("history", "lgbm_no_exog", "history"), on=KEYS, validate="1:1")
    split = pd.read_csv(f"{a.build}/series_owners.csv", usecols=["panel", "split_family"]).drop_duplicates()
    split = split.set_index("panel").split_family
    student = {3: 3.182, 8: 2.306}  # 97.5% points of the t distribution, by degrees of freedom
    totals, by_group, shared = [], [], []
    for number, ((part, freq), x) in enumerate(scores.groupby(["part", "freq"])):
        rows = x.groupby(["family", "panel", "owner"], as_index=False)[MODELS].mean()
        rows["split_family"] = rows.panel.map(split)
        point = group_logs(rows, np.ones(len(rows)))
        counts = rows.drop_duplicates(["family", "owner"]).family.value_counts()
        draws = redraw(rows, "family", rng)
        # US states appear in several groups. Here each state is drawn once for all of them.
        together = redraw(rows, "split_family", np.random.default_rng([DRAW_SEED, number]))
        for model, base, name in COMPARISONS:
            v = point[model] - point[base]
            i, j = MODELS.index(model), MODELS.index(base)
            b = np.nanmean(draws[:, :, i] - draws[:, :, j], axis=1)
            s = np.nanmean(together[:, :, i] - together[:, :, j], axis=1)
            half = student[len(v) - 1] * v.std(ddof=1) / len(v) ** 0.5
            left_out = [gain(v.drop(f).mean()) for f in v.index]
            head = {"part": part, "freq": freq, "comparison": name}
            totals.append({**head, "groups": len(v), "groups_better": int((v < 0).sum()), "owners": int(counts.sum()),
                           "gain_pct": gain(v.mean()), "owners_redrawn_low": gain(np.quantile(b, .975)),
                           "owners_redrawn_high": gain(np.quantile(b, .025)), "one_group_left_out_min": min(left_out),
                           "one_group_left_out_max": max(left_out), "groups_as_sample_low": gain(v.mean() + half),
                           "groups_as_sample_high": gain(v.mean() - half)})
            by_group += [{**head, "group": f, "owners": int(counts[f]), "gain_pct": gain(v[f])} for f in v.index]
            shared.append({**head, "groups": len(v), "distinct_owners": len(rows.drop_duplicates(["split_family", "owner"])),
                           "gain_pct": gain(v.mean()), "low": gain(np.quantile(s, .975)), "high": gain(np.quantile(s, .025))})
    save(totals, "public_gain_intervals", 3)
    save(by_group, "public_gain_by_group", 3)
    save(shared, "public_gain_shared_states", 3)


def public_seeds():
    """Repeat the public gains for every random seed that has both models."""
    out = []
    for file in sorted(glob.glob(f"{a.work}/public_extra_*.parquet")):
        seed = os.path.basename(file)[len("public_extra_"):-len(".parquet")]
        other = f"{a.work}/public_history_{seed}.parquet"
        if not os.path.exists(other):
            continue
        x = pd.concat([pd.read_parquet(file), pd.read_parquet(other).query("model == 'lgbm_no_exog'")])
        by = ["model", "part", "freq", "family", "panel"]
        z = np.log(x.groupby(by + ["owner"]).sql.mean().groupby(by).mean())
        z = z.groupby(by[:4]).mean().groupby(by[:3]).mean().unstack("model")
        out += [{"seed": seed, "part": part, "freq": freq, "extra_vs_seasonal": gain(v.lgbm_with_exog - v.seasonal_naive),
                 "history_vs_seasonal": gain(v.lgbm_no_exog - v.seasonal_naive),
                 "extra_vs_history": gain(v.lgbm_with_exog - v.lgbm_no_exog)} for (part, freq), v in z.iterrows()]
    save(pd.DataFrame(out).sort_values(["part", "freq", "seed"]), "public_gain_by_seed", 3)


def bank_gains(designs, rng, draws=2000):
    """Give the gain over each client's own past deciles, with intervals from redrawing the scored clients."""
    out, kept = [], {}
    for design in designs:
        scores = pd.read_parquet(f"{a.work}/bank_{design}.parquet")
        for channel, x in scores.groupby("channel"):
            for weeks in ("weeks 1-4", "weeks 5-32"):
                p = x.pivot(index="client", columns="model", values=weeks)
                n, model, base = len(p), p["history model"].to_numpy(), p["own past deciles"].to_numpy()
                k = rng.multinomial(n, np.full(n, 1 / n), draws)
                z = 100 * (1 - (k @ model) / (k @ base))
                kept[design, channel, weeks] = model, base
                out.append({"design": design, "channel": channel, "weeks": weeks[6:], "clients": n,
                            "loss_own_past_deciles": base.mean(), "loss_history_model": model.mean(),
                            "gain_pct": 100 * (1 - model.mean() / base.mean()),
                            "low": np.quantile(z, .025), "high": np.quantile(z, .975)})
    return out, kept


def bank_tables(rng):
    """Write the forward test and the effect of the activity rules, both on check clients."""
    save(bank_gains(("recorded", "forward", "forward65", "half_overlap", "half_forward"), rng)[0], "bank_forward_test", 5)
    rng = np.random.default_rng(SUBSET_SEED)
    out, kept = bank_gains(("half_matched", "half_screen64"), rng)
    for channel in ("payments", "turnover"):
        for weeks in ("weeks 1-4", "weeks 5-32"):
            matched, base = kept["half_matched", channel, weeks]
            screened, same = kept["half_screen64", channel, weeks]
            if not np.array_equal(base, same):
                raise ValueError("The two designs must score the same clients")
            n = len(base)
            k = rng.multinomial(n, np.full(n, 1 / n), 2000)
            z = 100 * (k @ (matched - screened)) / (k @ base)
            out.append({"design": "half_screen64 minus half_matched", "channel": channel, "weeks": weeks[6:], "clients": n,
                        "gain_pct": 100 * (matched - screened).mean() / base.mean(),
                        "low": np.quantile(z, .025), "high": np.quantile(z, .975)})
    save(out, "bank_activity_rules", 5)


def intervals():
    """Turn the saved scores into the result tables."""
    rng = np.random.default_rng(DRAW_SEED)
    public_tables(rng)
    public_seeds()
    bank_tables(rng)


def selection():
    """Compare training and check clients on the scale of the model, where 0 is the mean of a client's past 32 weeks."""
    out = []
    for who, path in (("training", "panels/mbd_clients_weekly.parquet"), ("check", "check/mbd_clients_weekly_check.parquet")):
        d = pd.read_parquet(f"{a.build}/{path}", columns=["series_id", "date", "payments", "turnover"])
        for channel in ("payments", "turnover"):
            x = d.pivot(index="series_id", columns="date", values=channel).to_numpy(float)
            for start in (0, 39):  # history weeks 1-32 or 40-71, then 32 weeks of targets
                past, target = x[:, start:start + 32], x[:, start + 32:start + 64]
                if np.isnan(past).any():
                    raise ValueError("Missing history")
                scale = np.sqrt(past.var(1, keepdims=True, ddof=1) + 0.1)
                z = np.nanmean(np.arcsinh((target - past.mean(1, keepdims=True)) / scale), axis=1)
                silent = 100 * (target[:, 20:].sum(1) == 0).mean() if start == 0 and channel == "payments" else np.nan
                out.append({"clients": who, "channel": channel, "target_weeks": f"{start + 33}-{start + 64}", "n": len(z),
                            "mean_target_on_model_scale": z.mean(), "standard_error": z.std(ddof=1) / len(z) ** 0.5,
                            "without_payment_in_weeks_53_64_pct": silent})
    save(pd.DataFrame(out).sort_values(["channel", "target_weeks", "clients"]), "training_client_selection", 4)


def save(rows, name, decimals):
    table = pd.DataFrame(rows).round(decimals)
    table.to_csv(f"{a.out}/{name}.csv", index=False)
    print(name, table.round(2).to_string(index=False), sep="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build", required=True, help="unpacked frozen build")
    parser.add_argument("--work", required=True, help="folder for the scores of single windows and clients")
    parser.add_argument("--notebook", default=os.path.join(HERE, NOTEBOOK), help="benchmark notebook, by default next to this script")
    parser.add_argument("--out", help="folder for the result tables, by default tables/ inside --work")
    parser.add_argument("--seed", type=int, default=MODEL_SEED, help="random seed of the public models")
    parser.add_argument("--rows", type=int, help="fewer training rows, for a quick trial of a bank design")
    parser.add_argument("task", choices=["public", "bank", "intervals", "selection"])
    parser.add_argument("design", nargs="?", help="history or extra for public, a name in DESIGNS for bank")
    a = parser.parse_args()
    if a.task in ("public", "bank") and a.design not in (("history", "extra") if a.task == "public" else DESIGNS):
        parser.error("unknown design")
    a.out = a.out or os.path.join(a.work, "tables")
    os.makedirs(a.work, exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    {"public": lambda: public(a.design), "bank": lambda: bank(a.design), "intervals": intervals, "selection": selection}[a.task]()
