"""Reads the dataset "Money Follows My Brother" and scores forecasts. Needs numpy, pandas and pyarrow.

    import sys; sys.path.append(folder); import money_records as mr
    table = mr.read_panel(folder, "sba_7a_states_weekly", split="train", fields=True)
    task = mr.benchmark_task(folder, "sba_7a_states_weekly", "test", "loans")
    print(mr.score(task, mr.seasonal_naive(task))[["mase", "sql"]].mean())

    bank = mr.bank_window(folder, "mbd_clients_weekly_check", "other_weeks")
    print(mr.bank_score(bank, mr.bank_naive(bank)).groupby("channel")["weeks_5_on"].mean())
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

LEVELS = np.arange(1, 10) / 10  # a forecast gives these nine quantiles for every step


def read_manifest(folder) -> dict:
    """Read the facts of every panel and the rules of the dataset.

    Inputs:
        folder: the folder that holds manifest.json.
    Returns:
        The manifest as a dictionary.
    """
    return json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))


def panel_facts(folder, name: str) -> dict:
    """Look up the facts of one panel, whether it is for training, for checks or optional.

    Inputs:
        folder: the folder of the dataset.
        name: name of the panel, for example "sba_7a_states_weekly".
    Returns:
        The entry of the panel in the manifest.
    """
    manifest = read_manifest(folder)
    for section in ("panels", "check_panels", "optional_panels"):
        if name in manifest[section]:
            return manifest[section][name]
    raise KeyError(f"{name} is not in the manifest")


def read_panel(folder, name: str, split: str = None, fields=False) -> pd.DataFrame:
    """Read a panel as a table with one row per series and step.

    Extra fields become columns named past_only:x or known_ahead:x, so that nobody mixes up what is known when. The real bank
    panels also get the calendar that fits their moved dates.

    Inputs:
        folder: the folder of the dataset.
        name: name of the panel.
        split: train, val, test, check or later. None gives all rows but the later ones.
        fields: False for the channels only, True for the extra fields too, "all" to add the fields that carry a caution in the
            manifest. Those can give away the future or hardly ever change, so read the caution first.
    Returns:
        The columns series_id, split, date, valid_flag, the channels, and the fields.
    """
    facts, folder = panel_facts(folder, name), Path(folder)
    later = split == "later"
    if later and "later_file" not in facts:
        raise ValueError(f"{name} has no later steps")
    frame = pd.read_parquet(folder / facts["later_file" if later else "path"])
    if fields and "fields_file" in facts:
        wanted = [n for n, f in facts["fields"].items() if fields == "all" or "caution" not in f]
        extra = pd.read_parquet(folder / facts["later_fields_file" if later else "fields_file"], columns=["series_id", "date", *wanted])
        if not extra[["series_id", "date"]].equals(frame[["series_id", "date"]]):
            raise ValueError(f"{name}: the field file has other rows than the panel")
        named = {f"{facts['fields'][n]['kind']}:{n}": extra[n] for n in wanted}
        frame = pd.concat([frame, pd.DataFrame(named)], axis=1)
    if fields and "calendar_file" in facts:
        calendar = pd.read_parquet(folder / facts["calendar_file"])
        calendar = calendar.rename(columns={c: f"known_ahead:{c}" for c in calendar.columns if c != "date"})
        frame = frame.merge(calendar, on="date", how="left", validate="many_to_one")
    return frame if split is None or later else frame[frame["split"] == split].reset_index(drop=True)


def read_answers(folder, name: str) -> pd.DataFrame:
    """Read what the clients of a bank panel did after each week. These are answers to predict and never inputs.

    Inputs:
        folder: the folder of the dataset.
        name: a panel of single bank clients, for example "mbd_clients_weekly".
    Returns:
        The columns series_id, date and one column per answer: 1 yes, 0 no, empty if it cannot be known.
    """
    clients = pd.read_parquet(Path(folder) / "features" / "mbd_clients.parquet", columns=["series_id", "panel"])
    wanted = set(clients.loc[clients["panel"] == name, "series_id"])
    if not wanted:
        raise ValueError(f"{name} is not a panel of single bank clients")
    answers = pd.read_parquet(Path(folder) / "labels" / "mbd_client_labels_weekly.parquet")
    return answers[answers["series_id"].isin(wanted)].reset_index(drop=True)


def benchmark_task(folder, name: str, part: str, channel: str, fields=False) -> dict:
    """Cut the benchmark windows of one channel of a panel of public records.

    The windows are listed in benchmark.csv. Shorter contexts are filled up on the left with empty steps, and steps that the
    source does not have are empty as well.

    Inputs:
        folder: the folder of the dataset.
        name: name of the panel.
        part: val, test, later or check.
        channel: the column to forecast.
        fields: as in read_panel.
    Returns:
        A dictionary. `context` and `future` are arrays [window, step], `windows` lists the windows, and `scale` is the mean
        absolute change from the same step of the year before, inside the context. With fields, `fields` holds an array [window,
        context + horizon] per field; the values of past_only fields after the context are removed.
    """
    facts = panel_facts(folder, name)
    listed = pd.read_csv(Path(folder) / "benchmark.csv", parse_dates=["context_start", "last_context_step", "last_forecast_step"])
    listed = listed[(listed["panel"] == name) & (listed["part"] == part)].reset_index(drop=True)
    if listed.empty:
        hint = "; use bank_window for the bank clients" if name.startswith("mbd_") else ""
        raise ValueError(f"{name} has no benchmark windows for {part}{hint}")

    # a window of the part `later` begins in the training rows and ends in the later ones
    frame = read_panel(folder, name, "train" if part == "later" else part, fields)
    if part == "later":
        frame = pd.concat([frame, read_panel(folder, name, "later", fields)], ignore_index=True)
    frame = frame[frame["series_id"].isin(set(listed["series_id"]))].sort_values(["series_id", "date"], kind="stable")
    extra = [c for c in frame.columns if ":" in c]
    frame[channel] = frame[channel].astype("float64").where(frame["valid_flag"] == 0)
    series = {s: t.set_index("date")[[channel, *extra]] for s, t in frame.groupby("series_id", sort=False)}

    horizon, longest = facts["horizon"], int(listed["context"].max())
    values = np.full((len(listed), longest + horizon, 1 + len(extra)), np.nan)
    for k, row in enumerate(listed.itertuples()):
        piece = series[row.series_id].loc[row.context_start:row.last_forecast_step].to_numpy("float64")
        if len(piece) != row.context + horizon:
            raise ValueError(f"{name} {row.series_id}: {len(piece)} steps instead of {row.context + horizon}")
        values[k, longest - row.context:] = piece

    season = read_manifest(folder)["seasonal_lag"][facts["freq"]]
    context, future = values[:, :longest, 0], values[:, longest:, 0]
    scale = np.nanmean(np.abs(context[:, season:] - context[:, :-season]), axis=1)
    task = {"panel": name, "part": part, "channel": channel, "freq": facts["freq"], "season": season, "windows": listed,
            "context": context, "future": future, "scale": scale}
    if fields:
        task["fields"] = {}
        for j, column in enumerate(extra, start=1):
            table = values[:, :, j].copy()
            if column.startswith("past_only:"):
                table[:, longest:] = np.nan  # not known yet when the forecast is made
            task["fields"][column] = table
    return task


def score(task: dict, forecast: np.ndarray, first: int = 1, last: int = None) -> pd.DataFrame:
    """Score a forecast for a benchmark task.

    Inputs:
        task: what benchmark_task returned.
        forecast: array [window, step, quantile level] with the nine levels 0.1 to 0.9.
        first: first forecast step that counts, from 1.
        last: last forecast step that counts. None means the end of the horizon.
    Returns:
        One row per window. `mase` is the absolute error of the median and `sql` twice the quantile loss, averaged over the nine
        levels. Both are means over the observed steps, divided by the scale of the window.
    """
    forecast = np.asarray(forecast, dtype="float64")
    if forecast.shape != (*task["future"].shape, len(LEVELS)):
        raise ValueError(f"the forecast has the shape {forecast.shape}, not {(*task['future'].shape, len(LEVELS))}")
    if not np.isfinite(forecast).all():
        raise ValueError("the forecast has empty or infinite values")
    part = slice(first - 1, last)
    miss = task["future"][:, part, None] - np.sort(forecast[:, part], axis=2)  # sorted, so that quantiles never cross
    loss = 2 * np.maximum(LEVELS * miss, (LEVELS - 1) * miss)
    out = task["windows"][["panel", "part", "series_id", "owner", "last_context_step"]].copy()
    out["channel"] = task["channel"]
    out["mase"] = np.nanmean(np.abs(miss[:, :, len(LEVELS) // 2]), axis=1) / task["scale"]
    out["sql"] = np.nanmean(loss.mean(axis=2), axis=1) / task["scale"]
    return out


def relative(folder, scores: pd.DataFrame, yardstick: pd.DataFrame, metric: str = "sql") -> dict:
    """Divide the scores of a model by those of a yardstick, so that panels can be compared.

    Means are taken over the windows and channels of an owner first and over the owners of a panel second. Panels that show the same
    money are joined with a geometric mean, then the kinds of money. So a source with many series or panels does not count more.

    Inputs:
        folder: the folder of the dataset.
        scores: tables of `score` for the model, one below the other.
        yardstick: the same for the yardstick, for example the seasonal naive forecast.
        metric: sql or mase.
    Returns:
        A dictionary with `panels`, `groups` and `all`. Below 1 the model is better than the yardstick.
    """
    def by_panel(table: pd.DataFrame) -> pd.Series:
        """Average the scores by owner and then by panel.

        Inputs:
            table: rows of `score`.
        Returns:
            One mean per panel.
        """
        return table.groupby(["panel", "owner"])[metric].mean().groupby("panel").mean()

    panels = by_panel(scores) / by_panel(yardstick)
    if panels.isna().any():
        raise ValueError("the two tables do not hold the same panels")
    group_of = {panel: group for group, names in read_manifest(folder)["same_money"].items() for panel in names}
    groups = np.exp(np.log(panels).groupby(panels.index.map(group_of)).mean())
    return {"panels": panels, "groups": groups, "all": float(np.exp(np.log(groups).mean()))}


def seasonal_naive(task: dict) -> np.ndarray:
    """Repeat the last year: the yardstick of the benchmark.

    The median is the value of the same step one year earlier. The other quantiles add the errors that this rule made inside the
    context, wider for the second and third year ahead.

    Inputs:
        task: what benchmark_task returned.
    Returns:
        A forecast [window, step, quantile level].
    """
    context, season, horizon = task["context"], task["season"], task["future"].shape[1]
    filled = pd.DataFrame(context).T.ffill().bfill().T.to_numpy()
    steps = np.arange(horizon)
    middle = filled[:, -season:][:, steps % season]
    errors = context[:, season:] - context[:, :-season]
    spread = np.nanquantile(errors, LEVELS, axis=1).T
    spread = spread - spread[:, [len(LEVELS) // 2]]
    years = np.sqrt(steps // season + 1)
    return middle[:, :, None] + spread[:, None, :] * years[None, :, None]


def bank_window(folder, name: str, window: str) -> dict:
    """Cut one of the fixed windows of a check panel of bank clients.

    Inputs:
        folder: the folder of the dataset.
        name: a panel in check/ whose name begins with mbd_.
        window: other_weeks, same_weeks_short or same_weeks_long. The manifest says what each one shows.
    Returns:
        A dictionary with `context` and `future` as arrays [client, channel, week], the names of the series and channels, the dates,
        and the class of activity of every client.
    """
    facts = panel_facts(folder, name)
    chosen = [w for w in facts.get("check_windows", []) if w.get("name") == window]
    if not chosen:
        raise ValueError(f"{name} has no window {window}")
    frame = read_panel(folder, name)
    dates = pd.DatetimeIndex(sorted(frame["date"].unique()))
    series = frame["series_id"].drop_duplicates().tolist()
    # every series of these panels has all weeks, in order, so the rows can simply be folded
    values = frame[facts["channels"]].to_numpy("float64").reshape(len(series), len(dates), len(facts["channels"])).transpose(0, 2, 1)
    (first, origin), (start, last) = chosen[0]["context_steps"], chosen[0]["horizon_steps"]
    clients = pd.read_parquet(Path(folder) / "features" / "mbd_clients.parquet").set_index("series_id")
    return {"panel": name, "window": window, "channels": facts["channels"], "series": series, "dates": dates[first:last + 1],
            "payments_per_week": clients["payments_per_week"].reindex(series).astype(str).to_numpy(),
            "context": values[:, :, first:origin + 1], "future": values[:, :, start:last + 1]}


def bank_score(bank: dict, forecast: np.ndarray, last: int = 32) -> pd.DataFrame:
    """Score a forecast for the bank clients.

    Every client is scaled by its own context first: less the mean, divided by the deviation, then arcsinh. Without this a few very
    large clients would decide the result. The first four weeks stand apart, because by our estimate many payments with these dates
    were made before the forecast starts.

    Inputs:
        bank: what bank_window returned.
        forecast: array [client, channel, week, quantile level] with the nine levels 0.1 to 0.9.
        last: last forecast week that counts, from 5 to 32.
    Returns:
        One row per client and channel with the error (twice the quantile loss, averaged over the nine levels) in `weeks_1_to_4` and
        in `weeks_5_on`.
    """
    forecast = np.asarray(forecast, dtype="float64")
    if forecast.shape != (*bank["future"].shape, len(LEVELS)):
        raise ValueError(f"the forecast has the shape {forecast.shape}, not {(*bank['future'].shape, len(LEVELS))}")
    if not np.isfinite(forecast).all():
        raise ValueError("the forecast has empty or infinite values")
    context = bank["context"]
    # the 0.1 keeps the scale of a client without payments away from zero
    mean, scale = context.mean(axis=2, keepdims=True), np.sqrt(context.var(axis=2, keepdims=True, ddof=1) + 0.1)
    truth = np.arcsinh((bank["future"] - mean) / scale)
    guess = np.arcsinh((np.sort(forecast, axis=3) - mean[..., None]) / scale[..., None])
    miss = truth[..., None] - guess
    loss = 2 * np.maximum(LEVELS * miss, (LEVELS - 1) * miss).mean(axis=3)
    clients, channels = loss.shape[:2]
    return pd.DataFrame({"panel": bank["panel"], "window": bank["window"], "series_id": np.repeat(bank["series"], channels),
                         "payments_per_week": np.repeat(bank["payments_per_week"], channels), "channel": np.tile(bank["channels"], clients),
                         "weeks_1_to_4": loss[:, :, :4].mean(axis=2).ravel(), "weeks_5_on": loss[:, :, 4:last].mean(axis=2).ravel()})


def bank_naive(bank: dict) -> np.ndarray:
    """Forecast the quantiles of the context for every week: a simple yardstick for the bank clients.

    Inputs:
        bank: what bank_window returned.
    Returns:
        A forecast [client, channel, week, quantile level].
    """
    flat = np.quantile(bank["context"], LEVELS, axis=2).transpose(1, 2, 0)
    return np.repeat(flat[:, :, None, :], bank["future"].shape[2], axis=2)
