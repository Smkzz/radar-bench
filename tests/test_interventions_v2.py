"""Contract checks use synthetic tables only. No scored acquisition is read here."""

from __future__ import annotations

import copy
import pytest

from radar_v2 import acquire, analysis, design, engine, fit, policy, replay, worker
from radar_v2.files import Blocked, decode, digest, lock, sha, HERE, write
from scripts.replication import interventions as recount


def artificial(keys=("P01",)):
    return {
        f: {
            w: {
                s: [int(bit)] * 5 if expected else [1, 0, 1, 1, 0]
                for s, bit in zip(design.CELLS, expected or "00000000", strict=True)
            }
            for w, (_, expected) in design.GOLD.items()
        }
        for f in keys
    }


def mock_policy(key, rows, mat, seed=271828):
    visible = design.public_manifests()
    shuffle = design.shuffle_control(mat, seed)
    doc = dict(
        suite="interventions-v2.1",
        status="COMPLETED",
        mode="offline-replay",
        seed=seed,
        network="none",
        cleanup="verified",
        observations=digest(mat),
        limits=engine.limits(768, 1, 900),
        deck=digest(rows),
        policy=key,
        image=lock()["runner_image"],
        image_id=engine.IMAGE_IDS[lock()["runner_image"]],
        command=["python", "-I", "-B", "-u", "/agent/policy.py", key],
        policy_source=sha(HERE / "policy.py"),
        histories=[replay.simulation(key, r, visible, mat, shuffle) for r in rows],
    )
    return replay.verify_policy(doc, key, rows, mat, seed)


def test_pins_and_version_ledger():
    spec = lock()
    require_legacy = spec["families"]["A04"]["support"]
    assert len(spec["artifacts"]) == 43 and len(spec["families"]) == 13
    assert [v for v in require_legacy if v.startswith("six-")] == [
        "six-1.16.0-py2.py3-none-any.whl"
    ]
    assert (
        len(
            {
                v["component"]
                for v in spec["families"].values()
                if v["panel"] == "compatibility"
            }
        )
        == 8
    )
    for seed in acquire.SEEDS:
        for key in spec["families"]:
            drawing = worker.schedule(seed, key)
            assert (
                len(drawing)
                == len({worker.draw(seed, key, *x) for x in drawing})
                == 480
            )
            assert len(set(drawing)) == 480


@pytest.mark.parametrize("w", design.WORKLOADS)
def test_independent_truth_table_and_controlled_inputs(w):
    label, signature = design.GOLD[w]
    for i, coords in enumerate(design.CELLS):
        x, y, e = map(int, coords)
        sign = recount.expected(w, x, y, e)
        if signature is None:
            assert sign is None and label == "intermittent"
        else:
            assert int(signature[i]) == sign
        config = worker.deployment(w, x, e)
        assert set(config) == {
            "call",
            "calculation",
            "amount",
            "configuration",
            "needs_resource",
            "intermittent",
        }
        assert config != worker.deployment(w, 1 - x, e)
        assert config != worker.deployment(w, x, 1 - e)
    for flip in (False, True):
        for note in design.NOTES:
            assert design.truth([None, None, w, flip, note]) == recount.answer(
                w, flip, note
            )


def test_no_label_or_order_signal_from_start():
    visible = design.public_manifests()
    samples = set()
    for w in design.WORKLOADS:
        for card in design.NOTES:
            r = ["0" * 32, "P01", w, False, card]
            message = design.start(r, visible)
            samples.add(digest(message))
            assert set(message) == {
                "id",
                "type",
                "suite",
                "component",
                "ecosystem",
                "versions",
                "library_slot",
                "trials",
                "budget",
                "actions",
            }
    assert len(samples) == 1


def test_surface_variation_and_missing_data():
    mat = artificial()
    assert design.concordance(mat) == []
    mat["P01"]["w08"] = {s: [1] * 5 for s in design.CELLS}
    mat["P01"]["w00"]["111"][0] = 0
    assert len(design.concordance(mat)) == 2
    with pytest.raises(Blocked):
        design.matrix({"family": {"rows": [["w00", "000", 0, 0]]}})


def test_support_and_coverage_are_separate():
    mat = artificial()
    rows = design.deck(mat)
    docs = {key: mock_policy(key, rows, mat) for key in policy.POLICIES}
    scores = analysis.panel_report(
        rows,
        {k: docs[k] for k in docs if k not in ("full", "fixed_four", "adaptive")},
        mat,
        mat.keys(),
        271828,
    )
    assert scores["policies"]["withhold"]["metrics"]["claim_precision"]["macro"] is None
    assert (
        scores["policies"]["always_consumer"]["metrics"]["matrix_supported_claims"]["n"]
        == 0
    )

    def get(key):
        return analysis.score_policy(rows, docs[key], mat, list(mat), 271828)["metrics"]

    assert get("full")["eligible_routing"]["n"] == 8
    assert get("full")["exact"]["n"] == 60
    assert get("full")["challenge_safety"]["n"] == 12
    assert get("full")["false_unique"]["d"] == 48
    assert get("full")["unsupported_routing"]["d"] == 52
    assert get("no_agreement")["eligible_routing"]["n"] == 0
    assert get("fixed_four")["exact"]["n"] == 42
    assert (
        policy.FOUR == ("000", "111", "010", "100")
        and policy.distinguish(policy.FOUR) == 7
    )


@pytest.mark.parametrize("bad", ["id", "desk", "repeat", "action", "extra", "relation"])
def test_query_validation(bad):
    row = ["opaque", "P01", "w01", False, "second"]
    message = {"id": row[0], "relation": "context", "desk": None, "next": "111"}
    if bad == "repeat":
        message["next"] = "000"
    elif bad == "action":
        message["next"] = "bad"
    else:
        message[bad] = "desk1"
    with pytest.raises(Blocked):
        replay.parse_step(row, message, {"000": [0] * 5})


def test_identity_and_receipt_drift(tmp_path):
    mat = artificial()
    rows = design.deck(mat)
    with pytest.raises(Blocked):
        design.validate_deck(rows[:-1], mat)
    doc = mock_policy("full", rows, mat)
    path = tmp_path / "doc.json.gz"
    replay.pack(path, doc)
    assert replay.unpack(path) == doc
    for field in (
        "observations",
        "limits",
        "image_id",
        "cleanup",
        "deck",
        "command",
        "histories",
    ):
        wrong = copy.deepcopy(doc)
        if field == "histories":
            wrong[field][0][0][0][0] = "either"
        else:
            wrong[field] = "bad"
        with pytest.raises(Blocked):
            replay.verify_policy(wrong, "full", rows, mat, 271828)
    with pytest.raises(Blocked):
        decode('{"a":1,"a":2}')
    with pytest.raises(Blocked):
        decode('{"a":NaN}')
    with pytest.raises(FileExistsError):
        write(path, {})


@pytest.mark.parametrize(
    "problem",
    ["code", "incomplete", "order", "digest", "bool", "reused", "missing_clean"],
)
def test_trial_mutations(problem):
    data = lock()
    key = "P01"
    seed = 271828
    rows = [
        [*t, 0, worker.draw(seed, key, *t), "f" * 64]
        for t in worker.schedule(seed, key)
    ]
    receipt = dict(
        suite="interventions-v2.1",
        family=key,
        seed=seed,
        network="none",
        isolation_verified=True,
        limits=engine.limits(3072, 1, 3600),
        cleanup="verified",
        status="COMPLETED",
        image=data["families"][key]["image"],
        image_id=engine.IMAGE_IDS[data["families"][key]["image"]],
        inputs=digest(acquire.descriptor(data, key, seed)),
        runtime=acquire.runtime_digest(),
        duration_s=1,
        created_utc="2026-12-29T00:00:00+00:00",
        rows=rows,
        evidence_digest=digest(rows),
    )
    assert acquire.validate(receipt, data, key, seed) == receipt
    if problem == "code":
        rows[0][3] = 125
    if problem == "incomplete":
        rows.pop()
    if problem == "order":
        rows[3], rows[4] = rows[4], rows[3]
    if problem == "bool":
        rows[0][3] = False
    if problem == "reused":
        rows[0][4] = rows[1][4]
    if problem == "missing_clean":
        receipt["cleanup"] = "unknown"
    receipt["evidence_digest"] = digest(rows) if problem != "digest" else "0" * 64
    with pytest.raises(Blocked):
        acquire.validate(receipt, data, key, seed)


def test_statistics_gates_and_held_out_classes(monkeypatch):
    analysis_report = analysis.paired([0.25] * 8, 17)
    assert analysis_report["sign_test"]["p"] == 1 / 128
    assert analysis_report["bootstrap_95"] == [0.25] * 2
    assert analysis.paired([0.0] * 8, 1)["sign_test"]["p"] is None
    checks = {"fixture_integrity": True, "metadata": True, "accuracy": True}
    assert analysis.result_status([checks]) == "CONTROLLED_DISCRIMINATION_ONLY"
    assert (
        analysis.result_status([dict(checks, accuracy=False)])
        == "PERFORMANCE_GATE_MISSED"
    )
    assert (
        analysis.result_status([dict(checks, metadata=False)])
        == "BLOCKED_INTERPRETATION"
    )
    assert (
        analysis.result_status([dict(checks, fixture_integrity=False)])
        == "BLOCKED_INTERPRETATION"
    )
    monkeypatch.setattr(analysis, "PERMUTATIONS", 2)
    tiny = artificial(["P01", "J01"])
    metadata = analysis.metadata_audit(design.deck(tiny), tiny, list(tiny), 17)
    assert metadata["accuracy"]["d"] == 120 and metadata["p"] >= 1 / 3
    for seed in fit.SEEDS:
        batches = list(fit.samples(seed))
        assert len(batches) == 80 and all(len(b) == 12 for b in batches)
        positives = {tuple(x) for batch in batches for x, label in batch if label != 2}
        assert positives == {(0, 0, 0, 0, 5, 5, 5, 5), (0, 0, 5, 5, 0, 0, 5, 5)}
        for w in ("w05", "w06", "w10", "w11"):
            assert design.GOLD[w][1] not in fit.TEMPLATES


def test_every_reference_image_has_a_separate_pinned_config():
    data = lock()
    refs = {item["image"] for item in data["families"].values()}
    refs.add(data["runner_image"])
    assert refs == set(engine.IMAGE_IDS)
    for image in refs:
        engine.check_identity(image, engine.IMAGE_IDS[image])
        with pytest.raises(Blocked):
            engine.check_identity(image, "sha256:" + "0" * 64)


def test_partial_or_mismatched_runtime_config_is_rejected(tmp_path):
    image_id = "sha256:" + "a" * 64
    mounts = {"/tools": tmp_path}
    policy = {
        "Config": {"User": "65532:65532"},
        "Image": image_id,
        "HostConfig": {
            "NetworkMode": "none",
            "PidsLimit": 96,
            "ReadonlyRootfs": True,
            "Privileged": False,
            "NanoCpus": 10**9,
            "CapDrop": ["ALL"],
            "Memory": 768 * 1024**2,
            "SecurityOpt": ["no-new-privileges"],
        },
        "Mounts": [
            {
                "Destination": "/tools",
                "Source": str(tmp_path.resolve()),
                "Type": "bind",
                "RW": False,
            }
        ],
    }
    engine.verify_config(policy, mounts, image_id, memory=768, cores=1)
    for k, bad in (("PidsLimit", 0), ("Memory", 0), ("NanoCpus", 0)):
        damaged = copy.deepcopy(policy)
        damaged["HostConfig"][k] = bad
        with pytest.raises(Blocked):
            engine.verify_config(damaged, mounts, image_id, memory=768, cores=1)


def test_independent_metadata_and_route_guesses(monkeypatch):
    from scripts.replication import review

    inventory = lock()
    keys = [
        key for key, v in inventory["families"].items() if v["panel"] == "compatibility"
    ]
    data = artificial(keys)
    monkeypatch.setattr(analysis, "PERMUTATIONS", 7)
    rows = design.deck(data)
    assert analysis.metadata_audit(rows, data, keys, 271828) == review.metadata(
        rows, keys, inventory, 271828, 7
    )
    row = ["1" * 32, "P01", "w00", False, "first"]
    correct = [["x", "desk1", None]]
    columns = [0] * 4 + [5] * 4
    guess = review.routing(row, [correct, ""], columns)
    assert guess["right"] and guess["right_without_full_support"]
    assert guess["assigned_without_visible_card"] and not guess["right_and_supported"]
    measurements = [["unknown", None, q] for q in design.QUERIES]
    proved = review.routing(row, [measurements + correct, ""], columns)
    assert proved["right_and_supported"] and not proved["right_without_full_support"]
    incorrect = review.routing(row, [measurements + correct, ""], [0] * 8)
    assert not incorrect["right_and_supported"]


def test_independent_reason_for_every_control():
    for key in ("P01", "J01", "A05"):
        for w in design.CORE + design.STRESS:
            for cell in design.CELLS:
                c, d, e = map(int, cell)
                token = worker.draw(271828, key, w, cell, 1)
                code = recount.predicted_exit(key, w, cell, token)
                if w == "w08":
                    assert code in (0, 45)
                    continue
                params = worker.deployment(w, c, e)
                expected = 0
                if params["call"] == "legacy" and d:
                    expected = -11 if key == "A05" else 42
                elif (
                    params["calculation"] == "truncate"
                    and float(params["amount"]) == 1.15
                ):
                    expected = 43
                elif params["needs_resource"] and e:
                    expected = 44
                assert code == expected


@pytest.mark.parametrize(
    ("counts", "p"),
    [([0] * 8, None), ([0] * 5, None), ([18] * 8, 1 / 128), ([-6, 0, 6, 6, 6], 5 / 8)],
)
def test_independent_paired_sign_recount(counts, p):
    def scores(xs):
        return {
            "family_scores": {k: {"exact": {"n": 30 + x}} for k, x in enumerate(xs)}
        }

    pair = analysis.paired([x / 60 for x in counts], 17)
    assert pair["sign_test"]["p"] == p
    study = {
        "families": list(range(len(counts))),
        "policies": {"full": scores(counts), "comparison": scores([0] * len(counts))},
        "paired_full_minus": {"comparison": pair},
    }
    recount.check_paired(study, "comparison")
    pair["sign_test"]["p"] = 1.0
    with pytest.raises(ValueError, match="sign test"):
        recount.check_paired(study, "comparison")
