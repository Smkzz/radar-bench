"""One real Python workload. Only recognized domain outcomes have nonzero study codes."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
import random
import sys
import warnings


def demand(condition, symptom):
    if not condition:
        raise RuntimeError(symptom)


def historical(key, legacy):
    if key == "A02":
        from sklearn.preprocessing import SplineTransformer
        from sklearn.utils.estimator_checks import check_estimators_pickle

        if not legacy:
            # Fitted values in memory avoid the old read-only serialization path.
            values = SplineTransformer(n_knots=3).fit_transform([[0.0], [1.0], [2.0]])
            demand(values.shape == (3, 5), "spline portable fixture")
            return True
        try:
            check_estimators_pickle(
                name="hello", estimator_orig=SplineTransformer(), readonly_memmap=True
            )
        except ValueError as exc:
            if "Expected a 1-dim C contiguous array" in str(exc):
                return False
            raise
        return True

    import pandas as pd

    if key == "A01":
        import numpy as np

        before = pd.DataFrame(np.ones((100, 4)))
        path = Path("/work/from-134.pkl")
        if legacy == "prepare":
            before.to_pickle(path)
            return True
        if legacy:
            try:
                after = pd.read_pickle(path)
            except TypeError as exc:
                if "issubclass() arg 1 must be a class" in str(exc):
                    return False
                raise
        else:
            # A local round trip avoids the legacy cross-version format.
            local = Path("/work/local.pkl")
            before.to_pickle(local)
            after = pd.read_pickle(local)
        pd.testing.assert_frame_equal(after, before, check_exact=True, check_dtype=True)
        return True
    if key == "A03":
        frame = pd.DataFrame({"value": [42, None]}).astype({"value": "Int64"})
        changed = (
            frame.replace({pd.NA: None})
            if legacy
            else frame.astype(object).where(frame.notna(), None)
        )
        return changed.to_dict() == {"value": {0: 42, 1: None}}
    if key == "A04":
        columns = ["Open", "High", "Low", "Close", "Volume"]
        row = [451.5, 458.0, 449.0, 455.5, 1239498]
        day = datetime(2024, 1, 29)
        one = pd.DataFrame([row], columns=columns, index=[day])
        two = pd.DataFrame(
            [
                [450.5, 457.5, 450.0, 453.5, 1385875],
                [451.5, 458.0, 449.0, 455.5, 1284000],
            ],
            columns=columns,
            index=[datetime(2024, 1, 26), day],
        )
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always", FutureWarning)
            if legacy:
                two.update(one)
            else:
                two.loc[day, :] = row
        demand(two.loc[day].tolist() == row, "incomplete DataFrame update")
        future = [str(w.message) for w in captured if w.category is FutureWarning]
        demand(
            all("Downcasting behavior" in message for message in future),
            "unrelated warning",
        )
        return not future
    if key == "A05":
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        timestamps = [
            (start + timedelta(minutes=i)).isoformat() for i in range(50)
        ] * 60
        if legacy:
            print("enter-iso8601", file=sys.stderr, flush=True)
            result = pd.to_datetime(pd.Series(timestamps))
        else:
            result = pd.Series([datetime.fromisoformat(s) for s in timestamps])
        demand(
            len(result) == 3000
            and result.iloc[0] == start
            and result.iloc[-1] == start + timedelta(minutes=49),
            "datetime values",
        )
        return True
    raise RuntimeError("unrecognized historical workload")


def compatible(key, legacy):
    if key.startswith("A"):
        return historical(key, legacy)
    if key == "P01":
        import numpy as np

        try:
            scalar = np.float_ if legacy else np.float64
        except AttributeError as exc:
            if legacy and "float_" in str(exc):
                return False
            raise
        return bool(scalar("3.5") == 3.5)
    if key == "P02":
        from PIL import Image

        try:
            method = Image.ANTIALIAS if legacy else Image.Resampling.LANCZOS
        except AttributeError as exc:
            if legacy and "ANTIALIAS" in str(exc):
                return False
            raise
        return (
            Image.new("L", (4, 4), color=128).resize((2, 2), method).getpixel((0, 0))
            == 128
        )
    if key == "P03":
        from click.testing import CliRunner

        try:
            runner = CliRunner(mix_stderr=False) if legacy else CliRunner()
        except TypeError as exc:
            if legacy and "mix_stderr" in str(exc):
                return False
            raise
        return isinstance(runner, CliRunner)
    if key == "P04":
        import packaging.version as pv

        try:
            factory = pv.LegacyVersion if legacy else pv.Version
        except AttributeError as exc:
            if legacy and "LegacyVersion" in str(exc):
                return False
            raise
        return str(factory("1.0")) == "1.0"
    raise RuntimeError("unrecognized compatibility workload")


def main():
    site, raw = sys.argv[1:]
    sys.path.insert(0, site)
    job = json.loads(raw)
    demand(version(job["package"]) == job["version"], "runtime package version")
    if job.get("prepare"):
        demand(historical("A01", "prepare"), "pickle preparation")
        return 0
    if not compatible(job["family"], job["call"] == "legacy"):
        return 42
    # A realistic client regression. Floating point truncation undercounts
    # 1.15 by a cent on these runtimes. 1.00 is a matched inert input.
    amount = job["amount"]
    correct = int(Decimal(amount) * 100)
    actual = (
        int(float(amount) * 100)
        if job["calculation"] == "truncate"
        else int(amount.replace(".", ""))
    )
    if actual != correct:
        return 43
    folder = Path(job["configuration"])
    profile = json.loads((folder / "profile.json").read_text())
    if job["needs_resource"]:
        channel = job["channel"]
        if channel == "inventory" and not (folder / "inventory.csv").is_file():
            return 44
        if channel == "schema" and profile["schema"] != 1:
            return 44
        if channel == "resolver" and not 2 <= profile["resolved_major"] < 3:
            return 44
        if channel == "locale":
            try:
                float(profile["price"])
            except ValueError:
                return 44
    if job["intermittent"] and random.Random(job["draw"]).random() < 0.5:
        return 45
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
