"""Decision-17 phase-3 GP fits, noisy-HV baselines, ARD boxes and genuine bounded proposals."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from sketch2sim.optim.engine.loop import ObjectiveMissing
from sketch2sim.optim.engine.reference import Frame, ReferencePoint
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec, Space

from .fake_hysys import no_real_hysys  # noqa: F401  (autouse native-dispatch guard)


@pytest.fixture(scope="module")
def backend(tmp_path_factory):
    """The optional BoTorch extension uses only this test's temporary build cache."""
    cache = tmp_path_factory.mktemp("densify_torch_extensions")
    with pytest.MonkeyPatch.context() as env:
        env.setenv("TORCH_EXTENSIONS_DIR", str(cache))
        torch = pytest.importorskip("torch")
        pytest.importorskip("botorch")
        from sketch2sim.optim.engine import acquisition, models

        original_threads = torch.get_num_threads()
        torch.set_num_threads(1)
        try:
            yield SimpleNamespace(torch=torch, models=models, acquisition=acquisition)
        finally:
            torch.set_num_threads(original_threads)


def problem(names=("cost", "recovery"), directions=("min", "max"), slacks=("g",)):
    objectives = tuple(
        ObjectiveSpec(key, direction)
        for key, direction in zip(names, directions, strict=True)
    )
    candidates = (Candidate("u", 0.0, 1.0, 0.4), Candidate("v", 0.0, 1.0, 0.6))
    space = Space(SearchSpec(candidates, objectives, tuple(slacks)), kept=("u",))
    ideal = {o.id: 0.0 if o.direction == "min" else 10.0 for o in objectives}
    nadir = {o.id: 10.0 if o.direction == "min" else 0.0 for o in objectives}
    values = {o.id: 11.0 if o.direction == "min" else -1.0 for o in objectives}
    frame = Frame(ideal, nadir, "converged", 5)
    reference = ReferencePoint(values, "converged", 5)
    return SimpleNamespace(space=space, frame=frame, reference=reference)


def row(
    index, metrics=None, *, origin="init", base="current", ok=True, slacks=None, x=None
):
    s = {"g": 0.25, "outlet": 2.0} if slacks is None else dict(slacks)
    return {
        "eval_id": index,
        "base_case_id": base,
        "origin": origin,
        "x": {"u": index / 10, "v": 0.6} if x is None else x,
        "gate": {
            "status": "ok" if ok else "failed",
            "slacks": s,
            "scaled_slacks": dict(s),
        },
        "metrics": {"cost": index, "recovery": index + 1}
        if metrics is None
        else metrics,
    }


def fit(backend, p, rows, **changes):
    args = dict(
        base_case_id="current",
        space=p.space,
        frame=p.frame,
        reference=p.reference,
        required_slacks=("g", "outlet"),
        seed=173,
    )
    args.update(changes)
    return backend.models.fit_densify_models(rows, **args)


@pytest.fixture
def capture(backend, monkeypatch):
    fits = []

    def gp(x, y):
        data = SimpleNamespace(x=x.copy(), y=y.copy())
        fits.append(data)
        return data

    def classifier(x, y, seed):
        return SimpleNamespace(x=x.copy(), y=y.copy(), seed=seed)

    monkeypatch.setattr(backend.models, "fit_gp", gp)
    monkeypatch.setattr(backend.models, "fit_classifier", classifier)
    return fits


def test_masks_coordinates_baseline_and_signed_frame(backend, capture):
    p = problem()
    rows = [
        row(1, origin="base"),
        row(
            2,
            origin="screening",
            x={"u": 0.2, "v": 0.95},
            slacks={"g": -0.4, "outlet": 0},
        ),
        row(3, origin="init", slacks={"g": None, "outlet": 1.0}),
        row(4, origin="backbone", slacks={"g": 0.1, "outlet": -1.0}),
        row(5, {"cost": 5, "recovery": None}, origin="densify"),
        row(6, origin="densify", ok=False),
        row(7, origin="drift_check"),
        row(8, base="other"),
    ]
    before = deepcopy(rows)
    models = fit(backend, p, rows)
    assert models.classifier_only_reason is None
    assert models.classifier.seed == 173
    np.testing.assert_array_equal(models.classifier.y, [1, 1, 1, 1, 1, 0])
    assert models.classifier.x[1].tolist() == [0.2, 0.95]
    assert list(models.objectives) == ["cost", "recovery"]
    assert list(models.slacks) == ["g"]
    np.testing.assert_allclose(
        models.objectives["cost"].y, [-0.1, -0.2, -0.3, -0.4, -0.5]
    )
    np.testing.assert_allclose(
        models.objectives["recovery"].y, [-0.8, -0.7, -0.6, -0.5]
    )
    np.testing.assert_allclose(models.slacks["g"].y, [0.25, -0.4, 0.1, 0.25])
    assert models.baseline_eval_ids == (1, 2, 3)
    np.testing.assert_allclose(models.baseline_x, [[0.1, 0.6], [0.2, 0.95], [0.3, 0.6]])
    np.testing.assert_allclose(models.ref_point, [-1.1, -1.1])
    assert rows == before


@pytest.mark.parametrize(
    ("signed", "scaled", "eligible"),
    [
        ({"g": -1.0, "outlet": 0.0}, {"g": -1.0, "outlet": 0.0}, True),
        ({"g": None, "outlet": 2.0}, {"g": None, "outlet": 1.0}, True),
        ({"g": 0.1, "outlet": None}, {"g": 0.1, "outlet": None}, False),
        ({"g": 0.1, "outlet": -1.0}, {"g": 0.1, "outlet": -0.5}, False),
        ({"g": 0.1, "outlet": 1.0}, {"g": 0.1, "outlet": -0.5}, False),
        ({"g": 0.1, "outlet": None}, {"g": 0.1, "outlet": 0.2}, False),
        ({"g": True, "outlet": 1.0}, {"g": True, "outlet": 1.0}, False),
        ({"g": 0.1, "outlet": "1"}, {"g": 0.1, "outlet": "1"}, False),
        ({"g": 0.1, "outlet": np.inf}, {"g": 0.1, "outlet": 0.2}, False),
        ({"g": 0.1, "outlet": 1.0}, {"g": 0.1}, False),
        ({"g": 0.1}, {"g": 0.1}, False),
        (None, {}, False),
        ([], [], False),
    ],
)
def test_baseline_constraints(backend, capture, signed, scaled, eligible):
    current = row(3)
    current["gate"].update(slacks=signed, scaled_slacks=scaled)
    result = fit(backend, problem(), [row(1), row(2), current])
    assert (3 in result.baseline_eval_ids) == eligible
    assert len(result.objectives["cost"].y) == 3


def test_omitted_sparse_gp_is_a_required_unmodelled_constraint(backend, capture):
    rows = [
        row(1, slacks={"g": -0.1, "outlet": 1}),
        row(2, slacks={"g": None, "outlet": 1}),
    ]
    m = fit(backend, problem(), rows)
    assert tuple(m.objectives) == m.objective_ids and m.slacks == {}
    assert m.left_out == {"g": "fewer than 2 rows carry it"}
    assert not m.baseline_eval_ids and m.baseline_x.shape == (0, 2)
    assert m.classifier_only_reason == "no eligible complete baseline observation"
    rows[0]["gate"]["slacks"]["g"] = rows[0]["gate"]["scaled_slacks"]["g"] = 0.0
    assert fit(backend, problem(), rows).baseline_eval_ids == (1,)


def test_unconstrained_gate_and_flat_reference(backend, capture):
    p = problem(slacks=())
    p.frame = replace(
        p.frame,
        ideal={"cost": 1.0, "recovery": 10.0},
        nadir={"cost": 1.0, "recovery": 0.0},
        flat=("cost",),
    )
    m = fit(backend, p, [row(1, slacks={}), row(2, slacks={})], required_slacks=())
    assert m.baseline_eval_ids == (1, 2)
    np.testing.assert_allclose(m.objectives["cost"].y, [0.0, -1.0])
    np.testing.assert_allclose(m.ref_point, [-10.0, -1.1])


def test_classifier_only_sparse_startup_and_no_complete_tuples(backend, capture):
    p = problem()
    m = fit(backend, p, [row(1, ok=False)], frame=None, reference=None)
    assert m.classifier_only_reason == "no frozen reference at sparse startup"
    assert not m.baseline_eval_ids and m.objectives == {}
    assert backend.models.densify_lengthscales(m, [0]) is None
    m = fit(backend, p, [row(1), row(2, {"cost": 4, "recovery": None})])
    assert m.classifier_only_reason == "insufficient observations for: recovery"
    assert m.baseline_eval_ids == (1,)
    rows = [
        row(i, {"cost": i if i <= 2 else None, "recovery": i if i > 2 else None})
        for i in range(1, 5)
    ]
    m = fit(backend, p, rows)
    assert len(m.objectives) == 2 and not m.baseline_eval_ids
    assert m.classifier_only_reason == "no eligible complete baseline observation"


def test_null_physical_objective_and_known_cost_input_fail_before_fitting(
    backend, capture
):
    names = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
    p = problem(names, ("min",) * 3)
    with pytest.raises(ObjectiveMissing, match="capex_MUSD"):
        fit(backend, p, [row(1, dict(zip(names, [None, 2.0, 3.0], strict=True)))])
    with pytest.raises(ObjectiveMissing, match="vessel_fill"):
        fit(backend, p, [row(1, ok=False)], missing_inputs=["vessel_fill"])
    assert capture == []


def test_frozen_reference_damage_does_not_become_classifier_only(backend, capture):
    p = problem()
    for malformed in (
        {"cost": 1.0},
        {"cost": False, "recovery": 2.0},
        {"cost": float("inf"), "recovery": 2.0},
    ):
        with pytest.raises(ValueError, match="frozen"):
            fit(
                backend,
                p,
                [row(1, ok=False)],
                reference=replace(p.reference, values=malformed),
            )
    with pytest.raises(ValueError, match="frozen"):
        fit(backend, p, [row(1)], frame=None, reference=None)
    with pytest.raises(ValueError, match="frozen"):
        fit(backend, p, [row(1, ok=False)], frame=None)
    with pytest.raises(ValueError, match="range"):
        fit(
            backend,
            p,
            [row(1)],
            frame=replace(p.frame, nadir={"cost": -1.0, "recovery": 0.0}),
        )
    assert not capture


def test_no_rows_wrong_objectives_or_missing_required_slack(backend, capture):
    with pytest.raises(ValueError, match="search rows"):
        fit(backend, problem(), [row(1, base="other"), row(2, origin="drift_check")])
    with pytest.raises(ValueError, match="required constraint"):
        fit(backend, problem(), [row(1)], required_slacks=("outlet",))
    with pytest.raises(ValueError, match="distinct objective"):
        fit(backend, problem(("cost", "cost"), ("min", "min")), [row(1)])
    assert not capture


def test_geometric_ard_on_retained_axes(backend, monkeypatch):
    factors = {
        "a": np.array([0.1, 99.0, 1.0]),
        "b": np.array([1.0, 0.001, 0.1]),
        "c": np.array([1.0, 2.0, 0.1]),
    }
    m = SimpleNamespace(
        objective_ids=("a", "b", "c"), objectives=factors, classifier_only_reason=None
    )
    monkeypatch.setattr(
        backend.models, "lengthscales", lambda model, dims: model[list(dims)]
    )
    weights = backend.models.densify_lengthscales(m, [0, 2])
    np.testing.assert_allclose(weights, [1.4677992676220695, 0.6812920690579612])
    assert np.prod(weights) == pytest.approx(1.0)
    factors["a"] *= 10
    m.objective_ids = ("c", "b", "a")
    np.testing.assert_allclose(backend.models.densify_lengthscales(m, [0, 2]), weights)
    for bad in (0.0, -1.0, np.inf, np.nan):
        factors["b"][0] = bad
        with pytest.raises(ValueError, match="lengthscales"):
            backend.models.densify_lengthscales(m, [0, 2])


@pytest.mark.parametrize("axes", [[], [-1], [0, 0], [0, False], [0, 3]])
def test_invalid_ard_axis_is_rejected(backend, monkeypatch, axes):
    m = SimpleNamespace(
        objective_ids=("a", "b"),
        objectives={"a": np.ones(2), "b": np.ones(2)},
        classifier_only_reason=None,
    )
    monkeypatch.setattr(
        backend.models, "lengthscales", lambda model, dims: model[list(dims)]
    )
    with pytest.raises(ValueError):
        backend.models.densify_lengthscales(m, axes)


def test_a_failed_variational_fit_propagates(backend, monkeypatch):
    from botorch.exceptions.errors import ModelFittingError

    def fail(*args):
        raise ModelFittingError("conditional covariance is not positive definite")

    monkeypatch.setattr(backend.models, "fit_gp", lambda *args: object())
    monkeypatch.setattr(backend.models, "fit_classifier", fail)
    with pytest.raises(ModelFittingError, match="covariance"):
        fit(backend, problem(), [row(1), row(2)])


@pytest.fixture(scope="module")
def real(backend):
    p = problem(("f1", "f2", "f3"), ("min",) * 3)
    rows = []
    for i, x in enumerate([0.04, 0.19, 0.33, 0.47, 0.62, 0.78, 0.94], start=1):
        observed = {"f1": 10 * x, "f2": 10 * (x - 0.4) ** 2, "f3": 10 * (1.0 - x)}
        rows.append(
            row(
                i,
                observed,
                origin="screening" if i in (2, 3, 4) else "init",
                ok=i != 2,
                slacks={"g": x - 0.2, "outlet": 1.0},
                x={"u": x, "v": {2: 0.85, 3: 0.26, 4: 0.12}.get(i, 0.6)},
            )
        )
    return fit(backend, p, rows)


def test_genuine_three_output_nehvi_with_classifier_and_gradient(backend, real):
    from botorch.acquisition.multi_objective.logei import (
        qLogNoisyExpectedHypervolumeImprovement,
    )
    from botorch.models import ModelListGP
    from botorch.models.transforms.outcome import Standardize

    torch = backend.torch
    torch.manual_seed(94)
    a = backend.acquisition.LogNEHVIWithFeasibility(real)
    assert isinstance(a.qlognehvi, qLogNoisyExpectedHypervolumeImprovement)
    assert isinstance(a.qlognehvi.model, ModelListGP)
    assert len(
        a.qlognehvi.model.models
    ) == 4 and a.qlognehvi.objective.outcomes.tolist() == [0, 1, 2]
    assert all(
        isinstance(gp.outcome_transform, Standardize) for gp in a.qlognehvi.model.models
    )
    assert a.qlognehvi.tau_max == 0.001 and a.qlognehvi.tau_relu == 0.000001
    np.testing.assert_allclose(a.qlognehvi.ref_point.cpu().numpy(), [-1.1] * 3)
    posterior_sample = torch.tensor([[[0.0, 0.0, 0.0, 0.25]]], dtype=torch.double)
    assert a.qlognehvi.constraints[0](posterior_sample).item() == -0.25
    pt = torch.tensor([[[0.62, 0.6]]], dtype=torch.double, requires_grad=True)
    value = a(pt)
    log_p = backend.models.log_p_feasible(real.classifier, pt).sum(dim=-1)
    torch.testing.assert_close(value, a.qlognehvi(pt) + log_p)
    gradient = torch.autograd.grad(value.sum(), pt)[0]
    assert torch.isfinite(value).all() and torch.isfinite(gradient).all()
    assert abs(gradient[0, 0, 0].item()) > 1.0e-9
    assert real.baseline_eval_ids == (1, 3, 4, 5, 6, 7)
    assert real.classifier.train_targets.numel() == 7
    assert backend.models.densify_lengthscales(real, [0]).tolist() == [1.0]


def test_real_seeded_candidate_holds_coordinate_and_repeats(backend, real):
    low, high = np.array([0.24, 0.6]), np.array([0.80, 0.6])
    first, v1 = backend.acquisition.propose_densify(real, low, high, {1: 0.6}, 50)
    second, v2 = backend.acquisition.propose_densify(real, low, high, {1: 0.6}, 50)
    np.testing.assert_allclose(first, second, rtol=0, atol=1.0e-12)
    assert v1 == pytest.approx(v2, rel=1.0e-10)
    assert np.isfinite(v1) and 0.24 <= first[0] <= 0.80 and first[1] == 0.6


def test_real_two_axis_and_classifier_only_proposals(backend):
    p = problem()
    rows = [row(i) for i in range(1, 5)]
    fitted = fit(backend, p, rows)
    a = backend.acquisition.LogNEHVIWithFeasibility(fitted)
    assert a.qlognehvi.objective.outcomes.tolist() == [0, 1]
    sparse = fit(backend, p, [row(1, ok=False)], frame=None, reference=None)
    acq = backend.acquisition.LogNEHVIWithFeasibility(sparse)
    assert acq.qlognehvi is None
    pt = backend.torch.tensor([[[0.23, 0.6]]], dtype=backend.torch.double)
    backend.torch.testing.assert_close(
        acq(pt), backend.models.log_p_feasible(sparse.classifier, pt).sum(dim=-1)
    )


def test_scalar_api_still_uses_the_single_objective_model_and_acquisition(backend):
    from botorch.acquisition.logei import qLogNoisyExpectedImprovement

    x = np.array([[0.15], [0.4], [0.75], [0.95]])
    labels = np.array([1.0, 0.0, 1.0, 1.0])
    y = np.array([-0.6, np.nan, -0.2, -0.4])
    scalar = backend.models.fit_models(
        x, labels, y, {"g": np.array([0.1, np.nan, 0.2, -0.1])}, 37
    )
    assert isinstance(scalar, backend.models.Models) and not scalar.left_out
    np.testing.assert_equal(scalar.baseline_x[:, 0], [0.15, 0.75, 0.95])
    wrapper = backend.acquisition.LogNEIWithFeasibility(scalar)
    assert isinstance(wrapper.qlognei, qLogNoisyExpectedImprovement)
    assert wrapper.slack_ids == ("g",)
    candidate, value = backend.acquisition.propose(
        scalar, np.array([0.2]), np.array([0.7]), {}, 37
    )
    assert 0.2 <= candidate[0] <= 0.7 and np.isfinite(value)


@pytest.mark.parametrize(
    ("lo", "hi", "fixed"),
    [
        ([0.0, float("nan")], [1.0, 1.0], {}),
        ([0.0, 0.0], [1.1, 1.0], {}),
        ([0.0, 0.0], [1.0, 1.0], {2: 0.5}),
        ([0.0, 0.3], [1.0, 0.8], {1: 0.9}),
        ([0.0, 0.3], [1.0, 0.8], {1: float("nan")}),
        ([0.0, 0.1], [1.0, 0.7], {True: 0.3}),
    ],
)
def test_new_proposal_rejects_an_invalid_unit_box_before_construction(
    backend, lo, hi, fixed
):
    with pytest.raises(ValueError):
        backend.acquisition.propose_densify(None, np.array(lo), np.array(hi), fixed, 5)


@pytest.mark.parametrize("slack_id", ["g", "outlet"])
def test_zero_raw_with_nonzero_scaled_is_neither_a_target_nor_a_baseline(
    backend, capture, slack_id
):
    current = row(3)
    current["gate"]["slacks"][slack_id] = -0.0
    current["gate"]["scaled_slacks"][slack_id] = 2.0
    result = fit(backend, problem(), [row(1), row(2), current])
    assert result.baseline_eval_ids == (1, 2)
    assert result.slacks["g"].y.tolist() == (
        [0.25, 0.25] if slack_id == "g" else [0.25] * 3
    )
    assert len(result.objectives["cost"].y) == 3


def test_invalid_sparse_slack_cannot_create_a_model_or_baseline(backend, capture):
    invalid = row(2)
    invalid["gate"]["slacks"]["g"] = 0
    invalid["gate"]["scaled_slacks"]["g"] = 0.5
    jointly_missing = row(3, slacks={"g": None, "outlet": 1.0})
    result = fit(backend, problem(), [row(1), invalid, jointly_missing])
    assert "g" not in result.slacks and "g" in result.left_out
    assert result.baseline_eval_ids == (1,)


@pytest.mark.parametrize(
    ("raw", "scaled", "expected"),
    [
        (0.0, 2.0, None),
        (-0.0, -2.0, None),
        (0.0, -0.0, -0.0),
        (-0.0, 0.0, 0.0),
        (-0.0, -0.0, -0.0),
        (0.0, 0.0, 0.0),
        (5e-324, 0.0, 0.0),
        (-5e-324, -0.0, -0.0),
        (5e-324, -0.0, None),
        (-5e-324, 0.0, None),
        (1.0, -2.0, None),
        (-1.0, 2.0, None),
        (4.0, 2.0, 2.0),
        (-4.0, -2.0, -2.0),
        (None, None, None),
        (False, 0.0, None),
        (1.0, True, None),
        (float("inf"), 1.0, None),
        (1.0, float("nan"), None),
    ],
)
def test_shared_measured_slack_checks_finite_pair_and_preserves_zero_sign(
    raw, scaled, expected
):
    from sketch2sim.optim.engine.feasibility import measured_scaled_slack

    r = row(1)
    r["gate"]["slacks"]["g"] = raw
    r["gate"]["scaled_slacks"]["g"] = scaled
    got = measured_scaled_slack(r, "g")
    if expected is None:
        assert got is None
    else:
        assert got == expected and np.signbit(got) == np.signbit(expected)
    r["gate"]["status"] = "failed"
    assert measured_scaled_slack(r, "g") is None


@pytest.mark.parametrize(
    ("raw", "expected_ids"), [(5e-324, (1, 2, 3)), (-5e-324, (1, 2))]
)
def test_real_underflow_is_measured_and_raw_controls_unsampled_constraint(
    backend, capture, raw, expected_ids
):
    scaled = raw / 2.0
    assert scaled == 0.0
    r = row(3)
    for name in ("g", "outlet"):
        r["gate"]["slacks"][name] = raw
        r["gate"]["scaled_slacks"][name] = scaled
    result = fit(backend, problem(), [row(1), row(2), r])
    assert result.baseline_eval_ids == expected_ids
    assert len(result.slacks["g"].y) == 3
    assert np.signbit(result.slacks["g"].y[-1]) == np.signbit(raw)
