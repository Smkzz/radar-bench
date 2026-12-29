"""One real consumer operation, no simulated client, dependency or input fault."""

from __future__ import annotations

import hashlib
from importlib.metadata import distribution
import json
from pathlib import Path
import sys
import warnings


def demand(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def get_page(old_call):
    from starlette.applications import Starlette
    from starlette.responses import PlainTextResponse
    from starlette.routing import Route
    from starlette.testclient import TestClient

    async def greet(request):
        return PlainTextResponse("hello")

    app = Starlette(routes=[Route("/greet", greet)])
    with TestClient(app) as client:
        response = (
            client.get("/greet", allow_redirects=False)
            if old_call
            else client.get("/greet")
        )
        demand(response.status_code == 200 and response.text == "hello", "GET output")


def build_link(old_call):
    from flask import Flask, url_for

    app = Flask("paired")
    if old_call:

        def configure():
            return None

        demand(app.before_first_request(configure) is configure, "setup hook")
    else:
        app.add_url_rule("/ping", "ping", lambda: "ok")
        with app.test_request_context("/"):
            demand(url_for("ping", _anchor="part") == "/ping#part", "anchor output")


def render(old_call):
    import jinja2

    env = jinja2.Environment()
    if old_call:

        @jinja2.contextfilter
        def combine(context, name):
            return context["prefix"] + name

        env.filters["greet"] = combine
        out = env.from_string("{{ name | greet }}").render(prefix="hi ", name="Sam")
        demand(out == "hi Sam", "context filter output")
    else:
        out = env.from_string("{{ name | upper }}").render(name="Sam")
        demand(out == "SAM", "uppercase output")


def table(old_call):
    import pandas as pd

    if old_call:
        demand(list(pd.Series([7]).iteritems()) == [(0, 7)], "iteration output")
    else:
        from sqlalchemy import create_engine

        engine = create_engine("sqlite:///:memory:")
        try:
            frame = pd.read_sql_query("select 7 as mark", engine)
            demand(frame.to_dict("list") == {"mark": [7]}, "SQLite output")
        finally:
            engine.dispose()


PROBES = {"T1": get_page, "T2": build_link, "T3": render, "T4": table}
# Accept only previously identified API boundaries and escalated deprecations.
EXPECTED = {
    "T1": (
        (TypeError, "unexpected keyword argument 'app'", "app"),
        (TypeError, "unexpected keyword argument 'allow_redirects'", "allow_redirects"),
    ),
    "T2": (
        (
            ImportError,
            "cannot import name 'url_quote' from 'werkzeug.urls'",
            "url_quote",
        ),
        (
            AttributeError,
            "has no attribute 'before_first_request'",
            "before_first_request",
        ),
    ),
    "T3": (
        (
            ImportError,
            "cannot import name 'soft_unicode' from 'markupsafe'",
            "soft_unicode",
        ),
        (AttributeError, "has no attribute 'contextfilter'", "contextfilter"),
    ),
    "T4": (
        (
            AttributeError,
            "'OptionEngine' object has no attribute 'execute'",
            "engine_execute",
        ),
        (AttributeError, "'Series' object has no attribute 'iteritems'", "iteritems"),
    ),
}


WRAPPER = "<built-in function soft_unicode> returned a result with an exception set"
CAUSE = (
    "'soft_unicode' has been renamed to 'soft_str'. "
    "The old name will be removed in MarkupSafe 2.1."
)


def wrapped_digest():
    return hashlib.sha256((WRAPPER + "\n" + CAUSE).encode()).hexdigest()


def classify(key, strict, exception):
    if (
        key == "T3"
        and strict
        and type(exception) is SystemError
        and str(exception) == WRAPPER
        and type(exception.__cause__) is DeprecationWarning
        and str(exception.__cause__) == CAUSE
    ):
        return "wrapped_deprecation"
    if strict and isinstance(exception, DeprecationWarning):
        return "deprecation"
    for typ, text, label in EXPECTED[key]:
        if isinstance(exception, typ) and text in str(exception):
            return label
    return None


def main():
    job = json.loads(sys.argv[1])
    paths = list(job["installed"])
    sys.path[0:0] = paths
    for where, required in job["installed"].items():
        for name, version in required.items():
            entry = distribution(name)
            demand(
                entry.version == version
                and Path(entry.locate_file("")).resolve() == Path(where),
                "package name, location or version mismatch",
            )
    strict = job["strict"]
    warnings.simplefilter("error" if strict else "ignore", category=DeprecationWarning)
    try:
        PROBES[job["family"]](job["old_call"])
    except (
        DeprecationWarning,
        AttributeError,
        ImportError,
        TypeError,
        SystemError,
    ) as exc:
        label = classify(job["family"], strict, exc)
        if label is None:
            raise
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        origin = tb.tb_frame.f_globals["__name__"]
        detail = (
            wrapped_digest()
            if label == "wrapped_deprecation"
            else hashlib.sha256(str(exc).encode()).hexdigest()
        )
        print(json.dumps([label, type(exc).__name__, origin, tb.tb_lineno, detail]))
        return 42
    print(json.dumps(["ok", None, None, None, None]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
