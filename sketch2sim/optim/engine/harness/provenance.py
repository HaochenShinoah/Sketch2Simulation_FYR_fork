"""Pre-evaluation source and input evidence for analytical benchmark runs.

A fresh run claims its run.json exclusively before the solver starts. A completed
record binds the inputs and output bytes. An unsuccessful attempt retains its folder.

Analytical models declare their inputs in their search spec, instance/dataclass fields,
Python callable bindings, and ordinary class or inherited data referenced by those
methods. Directly referenced Python helper methods and property getters are followed
within the same class hierarchy. Scalar and structured calibration is supported.
Dynamic attribute lookup and opaque scientific descriptors cannot establish a replay.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import os
import platform
import re
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import fields, is_dataclass
from importlib import metadata
from pathlib import Path
from types import CodeType
from typing import Any

import numpy as np

from sketch2sim.optim.settings.loader import canonical_json

_OPTIM = Path(__file__).resolve().parents[2]
_PROJECT = _OPTIM.parents[1]
_PACKAGES = (
    "numpy",
    "scipy",
    "torch",
    "botorch",
    "gpytorch",
    "linear_operator",
    "SALib",
    "scikit-learn",
    "pymoo",
    "moocore",
    "pydantic",
)
_STANDARD = ("rows.jsonl", "summary.json")
_INPUT_FIELDS = (
    "version",
    "arm",
    "seed",
    "problem_sha256",
    "settings_sha256",
    "code_sha256",
    "python",
    "packages",
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _digest(value: Any) -> str:
    return _sha(canonical_json(value))


def _file_sha(path: Path) -> str:
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"expected a regular harness file: {path}")
    return _sha(path.read_bytes())


def _sources() -> tuple[dict[str, str], dict[str, str]]:
    engine, dependencies = {}, {}
    for path in sorted(_OPTIM.rglob("*.py")):
        if path.is_relative_to(_OPTIM / "engine"):
            engine[path.relative_to(_OPTIM / "engine").as_posix()] = _file_sha(path)
        else:
            dependencies[path.relative_to(_OPTIM).as_posix()] = _file_sha(path)
    return engine, dependencies


def _constant(value: Any) -> list:
    """Type-tagged Python constants; reference sharing and interpreter caches have no meaning here."""
    if isinstance(value, CodeType):
        return ["code", _code_digest(value)]
    if isinstance(value, tuple):
        return ["tuple", [_constant(v) for v in value]]
    if isinstance(value, frozenset):
        return ["frozenset", sorted((_constant(v) for v in value), key=canonical_json)]
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, float):
        return ["float", value.hex()]
    if isinstance(value, complex):
        return ["complex", value.real.hex(), value.imag.hex()]
    if value is Ellipsis:
        return ["ellipsis"]
    if value is None or type(value) in (bool, int, str):
        return [type(value).__name__, value]
    raise ValueError(f"unidentified Python code constant: {type(value).__name__}")


def _code_digest(code: CodeType) -> str:
    fields = (
        code.co_name,
        getattr(code, "co_qualname", code.co_name),
        code.co_argcount,
        code.co_posonlyargcount,
        code.co_kwonlyargcount,
        code.co_nlocals,
        code.co_stacksize,
        code.co_flags,
        code.co_code.hex(),
        getattr(code, "co_exceptiontable", b"").hex(),
        code.co_names,
        code.co_varnames,
        code.co_freevars,
        code.co_cellvars,
        [_constant(v) for v in code.co_consts],
    )
    return _digest(fields)


def _definition(item: Any) -> dict:
    name = item.__qualname__
    source_name = inspect.getsourcefile(item)
    info = {"name": name, "module": item.__module__}
    if source_name is not None:
        source = Path(source_name).absolute()
        if source.suffix == ".py" and source.is_file():
            info["file"] = (
                source.relative_to(_PROJECT).as_posix()
                if source.is_relative_to(_PROJECT)
                else source.name
            )
            info["sha256"] = _file_sha(source)
    if inspect.isfunction(item):
        info["loaded_code_sha256"] = _code_digest(item.__code__)
    elif "sha256" not in info:
        methods = {
            key: _code_digest(method.__code__)
            for key, method in vars(item).items()
            if inspect.isfunction(method)
        }
        if not methods:
            raise ValueError(f"unidentified analytical Python definition: {name}")
        info["loaded_methods"] = methods
    return info


def _names_in_code(code):
    names = set(code.co_names)
    for value in code.co_consts:
        if isinstance(value, CodeType):
            names.update(_names_in_code(value))
    return names


def _class_value(value, name):
    if inspect.isclass(value) or hasattr(type(value), "__get__"):
        raise ValueError(f"unverifiable class calibration descriptor: {name}")
    try:
        return _bound_parameter(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"unverifiable class calibration: {name}") from exc


def _class_calibration(owner, fn, watched):
    """Read declared class data without invoking a descriptor or walking arbitrary objects."""
    cls = owner if inspect.isclass(owner) else type(owner)
    hierarchy = [base for base in cls.__mro__ if base is not object]
    if any(
        {"__getattr__", "__getattribute__"} & vars(base).keys() for base in hierarchy
    ):
        raise ValueError("dynamic class calibration lookup cannot be verified")
    names, visited, found = _names_in_code(fn.__code__), set(), {}
    while names:
        name = names.pop()
        if name in visited:
            continue
        visited.add(name)
        if name in {"getattr", "vars", "__dict__", "__getattribute__"}:
            raise ValueError("dynamic scientific calibration lookup cannot be verified")
        if name.startswith("__"):
            continue
        for base in hierarchy:
            if name not in vars(base):
                continue
            value = vars(base)[name]
            key = f"{base.__module__}.{base.__qualname__}.{name}"
            if isinstance(value, property):
                value = value.fget
            elif isinstance(value, (classmethod, staticmethod)):
                value = value.__func__
            if inspect.isfunction(value):
                found[key] = _parameter(value)
                names.update(_names_in_code(value.__code__) - visited)
            elif inspect.ismemberdescriptor(value):
                # Slot storage is an instance input. Read the built-in slot directly.
                found[key] = _bound_parameter(value.__get__(owner, cls))
            else:
                captured = _class_value(value, name)
                found[key] = captured
                if watched is not None:
                    watched[base, name] = captured
                    if inspect.getattr_static(cls, name) is value:
                        watched[cls, name] = captured
    return found


def _method_binding(method, owner, watched=None):
    fn = getattr(method, "__func__", method)
    if not inspect.isfunction(fn):
        raise ValueError("unverifiable analytical method")
    captured = _parameter(fn)
    bound = getattr(method, "__self__", owner)
    if bound is not owner:
        if not is_dataclass(bound):
            raise ValueError("unverifiable bound receiver for analytical method")
        captured["bound_receiver"] = _bound_parameter(bound)
    captured["class_calibration"] = _class_calibration(bound, fn, watched)
    return captured


def _dataclass_state(item, capture):
    state = {
        "type": _definition(type(item)),
        "fields": {
            field.name: capture(getattr(item, field.name)) for field in fields(item)
        },
    }
    if callable(item):
        state["call"] = _method_binding(item.__call__, item)
    return state


def _bound_parameter(value: Any) -> Any:
    """Mutable and immutable containers, mapping order and callable bindings can affect a method."""
    if isinstance(value, (np.ndarray, np.generic)):
        if value.dtype.kind not in "biufc":
            raise ValueError("unverifiable non-numeric NumPy calibration")
        return {
            "numeric_dtype": value.dtype.str,
            "shape": list(value.shape),
            "sha256": _sha(value.tobytes(order="C")),
        }
    if isinstance(value, (list, tuple)):
        return [type(value).__name__, [_bound_parameter(v) for v in value]]
    if isinstance(value, Mapping):
        return [
            "mapping",
            [[_bound_parameter(k), _bound_parameter(v)] for k, v in value.items()],
        ]
    if isinstance(value, (bytes, complex, frozenset)) or value is Ellipsis:
        return _constant(value)
    if inspect.ismethod(value):
        if not is_dataclass(value.__self__):
            raise ValueError("unverifiable callable receiver in analytical input")
        return {
            "method": _parameter(value.__func__),
            "bound": _bound_parameter(value.__self__),
        }
    if is_dataclass(value) and not inspect.isclass(value):
        return _dataclass_state(value, _bound_parameter)
    return _parameter(value)


def _parameter(item: Any) -> Any:
    if item is None or isinstance(item, (bool, str, int)):
        return item
    if isinstance(item, float):
        return item if math.isfinite(item) else {"nonfinite": str(item)}
    if isinstance(item, Mapping):
        if not all(isinstance(key, str) for key in item):
            raise ValueError("analytical input maps need string keys")
        return {key: _parameter(value) for key, value in item.items()}
    if isinstance(item, (list, tuple)):
        return [_parameter(value) for value in item]
    if inspect.isclass(item):
        return {"class": _definition(item)}
    if inspect.isfunction(item):
        return {
            "function": _definition(item),
            "defaults": _bound_parameter(item.__defaults__),
            "kwdefaults": _bound_parameter(item.__kwdefaults__),
            "closure": [
                _bound_parameter(cell.cell_contents) for cell in item.__closure__ or ()
            ],
        }
    if is_dataclass(item):
        return _dataclass_state(item, _parameter)
    raise ValueError(f"unidentified analytical input of type {type(item).__name__}")


def _problem_inputs(problem: Any, watched=None) -> dict:
    spec = problem.spec()
    if is_dataclass(problem):
        definition = _parameter(problem)
    else:
        state = {
            key: value
            for key, value in vars(problem).items()
            if key not in ("evaluate", "spec")
        }
        definition = {"type": _definition(type(problem)), "fields": _parameter(state)}
    definition["methods"] = {
        name: _method_binding(getattr(problem, name), problem, watched)
        for name in ("spec", "evaluate")
    }
    units = getattr(problem, "objective_units", {})
    if not isinstance(units, Mapping):
        units = dict(zip((o.id for o in spec.objectives), units, strict=True))
    return {
        "name": problem.name,
        "objectives": [
            {"id": obj.id, "direction": obj.direction, "unit": units.get(obj.id)}
            for obj in spec.objectives
        ],
        "candidates": [
            {
                "id": c.id,
                "lower": c.lower,
                "upper": c.upper,
                "initial": c.initial,
                "search": c.searched,
            }
            for c in spec.candidates
        ],
        "gp_slacks": list(spec.gp_slacks),
        "required_slacks": list(
            spec.gp_slacks if spec.required_slacks is None else spec.required_slacks
        ),
        "definition": definition,
    }


def _versions() -> dict:
    versions = {}
    for name in _PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def _capture(problem: Any, arm: str, seed: int, settings: dict, watched=None) -> dict:
    engine, dependencies = _sources()
    try:
        description = _problem_inputs(problem, watched)
    except RecursionError as exc:
        raise ValueError(
            "cyclic analytical callable inputs cannot be verified"
        ) from exc
    values = {
        "version": 3,
        "arm": arm,
        "seed": seed,
        "settings": json.loads(canonical_json(settings)),
        "problem": description,
        "python": platform.python_version(),
        "packages": _versions(),
        "engine_sha256": engine,
        "dependency_sha256": dependencies,
        "settings_sha256": _digest(settings),
        "problem_sha256": _digest(description),
        "code_sha256": _digest([engine, dependencies]),
    }
    values["input_sha256"] = _digest({key: values[key] for key in _INPUT_FIELDS})
    return values


def _rows_bytes(rows: Sequence[dict]) -> bytes:
    return b"".join(canonical_json(row) + b"\n" for row in rows)


def _check_observations(
    prov: Mapping, proof: Mapping, rows: Sequence[dict] | None
) -> bool:
    count, digest, late = (
        proof["count"],
        proof["observed_sha256"],
        proof["native_acq_eval_ids"],
    )
    if (
        type(count) is not int
        or count < 0
        or not isinstance(digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        or not isinstance(late, list)
        or any(type(i) is not int or i < 1 for i in late)
        or len(set(late)) != len(late)
        or len(late) > count
        or (late and prov["arm"] != "nsga2")
    ):
        return False
    if rows is None:
        return True
    if len(rows) != count:
        return False
    originals = hashlib.sha256()
    late_ids, seen = set(late), set()
    for row in rows:
        number = row["eval_id"]
        if type(number) is not int or number < 1 or number in seen:
            return False
        seen.add(number)
        if number in late_ids:
            if row["origin"] != "nsga2" or not _valid_seconds(row["acq_s"]):
                return False
            row = {**row, "acq_s": None}
        originals.update(_rows_bytes([row]))
    return late_ids <= seen and originals.hexdigest() == digest


def _valid_seconds(value: Any) -> bool:
    try:
        return type(value) in (int, float) and math.isfinite(value) and value >= 0
    except OverflowError:
        return False


def validate_provenance(record: Mapping, *, rows: Sequence[dict] | None = None) -> dict:
    """Verify a completed record's seal, input evidence and optional observed rows."""
    try:
        prov = record["provenance"]
        valid = (
            prov["status"] == "complete"
            and type(prov["version"]) is int
            and prov["version"] == 3
            and uuid.UUID(hex=prov["source_run_id"]).hex == prov["source_run_id"]
            and _digest({k: v for k, v in record.items() if k != "record_sha256"})
            == record["record_sha256"]
            and _digest(prov["problem"]) == prov["problem_sha256"]
            and _digest(prov["settings"]) == prov["settings_sha256"]
            and _digest([prov["engine_sha256"], prov["dependency_sha256"]])
            == prov["code_sha256"]
            and _digest({k: prov[k] for k in _INPUT_FIELDS}) == prov["input_sha256"]
            and _check_observations(prov, record["observations"], rows)
            and (
                rows is None
                or _sha(_rows_bytes(rows)) == record["artifact_sha256"]["rows.jsonl"]
            )
        )
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError("invalid harness provenance") from exc
    if not valid:
        raise ValueError("incomplete or inconsistent harness provenance")
    return dict(prov)


def _write_new(path: Path, data: bytes) -> None:
    if path.resolve() != path:
        raise ValueError(f"linked harness output: {path}")
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


class HarnessRun:
    """A caller-owned reservation. Finish accepts the observed rows and native terminal summary."""

    def __init__(self, problem, arm, seed, settings, folder, extra_files):
        self._problem, self._settings = problem, settings
        self._watched = {}
        self._inputs = _capture(problem, arm, seed, settings, self._watched)
        self.input_sha256 = self._inputs["input_sha256"]
        self.problem_sha256 = self._inputs["problem_sha256"]
        self.settings_sha256 = self._inputs["settings_sha256"]
        self.source_run_id = uuid.uuid4().hex
        self.folder = folder
        self._files = (*_STANDARD, *extra_files)
        self._tracked_rows = None
        self._receipts: dict[int, bytes] = {}
        self._late_acq: dict[int, float] = {}
        self._journal = None
        self._journal_hash = hashlib.sha256()
        self._closed = False
        self.replay = None
        if folder is not None:
            self._claim()

    @property
    def evidence(self):
        """The input snapshot, detached so a caller cannot alter the reservation."""
        return json.loads(canonical_json(self._inputs))

    def _claim(self):
        folder = self.folder
        if folder.resolve() != folder:
            raise ValueError(f"linked harness destination: {folder}")
        folder.mkdir(parents=True, exist_ok=True)
        occupied = list(folder.iterdir())
        if occupied:
            self._reopen()
            return
        record = {
            "provenance": {
                **self._inputs,
                "source_run_id": self.source_run_id,
                "status": "running",
            }
        }
        _write_new(folder / "run.json", canonical_json(record) + b"\n")

    def _reopen(self):
        folder = self.folder
        try:
            if {p.name for p in folder.iterdir()} != {"run.json", *self._files}:
                raise ValueError("incomplete or unrelated files")
            blobs = {}
            for name in ("run.json", *self._files):
                path = folder / name
                if path.resolve() != path or not path.is_file():
                    raise ValueError("expected regular output")
                blobs[name] = path.read_bytes()
            record = json.loads(blobs.pop("run.json"))
            prov = validate_provenance(record)
            if prov["input_sha256"] != self.input_sha256:
                raise ValueError("different run inputs")
            if record["artifact_sha256"] != {k: _sha(v) for k, v in blobs.items()}:
                raise ValueError("stored artifact digest mismatch")
            rows = [json.loads(line) for line in blobs["rows.jsonl"].splitlines()]
            if not _check_observations(prov, record["observations"], rows):
                raise ValueError("stored observation receipt mismatch")
            summary = json.loads(blobs["summary.json"])
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise FileExistsError(
                f"{folder} already holds a run or unrelated files: {exc}"
            ) from exc
        self.replay = rows, summary, record
        self.source_run_id = prov["source_run_id"]
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, kind, exc, traceback):
        if not self._closed:
            self._fail("unfinished" if kind is None else kind.__name__)
            if kind is None:
                raise ValueError("harness run exited without a terminal record")
        return False

    def track(self, rows: list[dict]) -> None:
        """Bind the evaluator's cumulative row list; each new observation also needs observe()."""
        if (
            self._closed
            or self._tracked_rows is not None
            and self._tracked_rows is not rows
        ):
            raise ValueError("cannot change the harness observation list")
        self._tracked_rows = rows

    def observe(self, row: dict) -> None:
        """Keep a durable measurement before progressing. A killed process leaves this prefix."""
        if self._closed:
            raise ValueError("harness run already finished")
        number = row.get("eval_id")
        if type(number) is not int or number < 1 or number in self._receipts:
            reason = "each observed row needs a unique positive evaluation ID"
            self._fail(reason)
            raise ValueError(reason)
        data = _rows_bytes([row])
        self._receipts[number] = data
        self._journal_hash.update(data)
        if self.folder is not None:
            if self._journal is None:
                path = self.folder / (self.source_run_id + ".rows.partial")
                if path.resolve() != path:
                    raise ValueError("linked harness observation journal")
                self._journal = path.open("xb")
            self._journal.write(data)
            self._journal.flush()
            os.fsync(self._journal.fileno())
        for (cls, name), expected in self._watched.items():
            try:
                actual = _class_value(inspect.getattr_static(cls, name), name)
                if canonical_json(actual) == canonical_json(expected):
                    continue
            except (AttributeError, TypeError, ValueError):
                pass
            reason = f"class calibration changed during the analytical run: {cls.__qualname__}.{name}"
            self._fail(reason)
            raise ValueError(reason)

    def finalize_nsga_acquisition(self, eval_id: int, seconds: float) -> None:
        """Attach measured generation cost after pymoo's tell, once per observed NSGA row."""
        if (
            self._closed
            or self._inputs["arm"] != "nsga2"
            or type(eval_id) is not int
            or eval_id not in self._receipts
            or eval_id in self._late_acq
            or not _valid_seconds(seconds)
        ):
            raise ValueError("invalid late NSGA-II acquisition time")
        original = json.loads(self._receipts[eval_id])
        if original.get("origin") != "nsga2" or original["acq_s"] is not None:
            raise ValueError("no pending NSGA-II acquisition time on this observation")
        self._late_acq[eval_id] = seconds

    def _reconcile(self, rows):
        if len(rows) != len(self._receipts):
            raise ValueError("final rows differ from observed evaluation count")
        if self._tracked_rows is not None and self._tracked_rows is not rows:
            if _rows_bytes(self._tracked_rows) != _rows_bytes(rows):
                raise ValueError("tracked and final observation rows differ")
        for (number, raw), row in zip(self._receipts.items(), rows, strict=True):
            expected = raw
            if number in self._late_acq:
                expected = _rows_bytes(
                    [{**json.loads(raw), "acq_s": self._late_acq[number]}]
                )
            if expected != _rows_bytes([row]):
                raise ValueError(f"final row differs from observed evaluation {number}")

    def _close_journal(self, *, remove: bool):
        if self._journal is None:
            return
        path = Path(self._journal.name)
        self._journal.close()
        self._journal = None
        if remove:
            if _file_sha(path) != self._journal_hash.hexdigest():
                raise ValueError("harness observation journal changed")
            path.unlink()

    def _replace_claim(self, record):
        if self.folder is None:
            return
        path = self.folder / "run.json"
        if path.resolve() != path:
            raise ValueError("linked harness reservation")
        claim = json.loads(path.read_bytes())
        expected = {
            "provenance": {
                **self._inputs,
                "source_run_id": self.source_run_id,
                "status": "running",
            }
        }
        if claim != expected:
            raise ValueError("harness reservation no longer belongs to this run")
        temporary = path.with_name(self.source_run_id + ".tmp")
        _write_new(
            temporary,
            (
                json.dumps(record, ensure_ascii=True, allow_nan=False, indent=1) + "\n"
            ).encode("utf-8"),
        )
        os.replace(temporary, path)

    def _fail(self, reason, changed=None):
        try:
            self._close_journal(remove=False)
            if (
                self.folder
                and self._receipts
                and not (self.folder / "rows.jsonl").exists()
            ):
                _write_new(
                    self.folder / "rows.jsonl", b"".join(self._receipts.values())
                )
            self._replace_claim(
                {
                    "provenance": {
                        **self._inputs,
                        "source_run_id": self.source_run_id,
                        "status": "incomplete",
                    },
                    "error": reason,
                    **({"changed_inputs": changed} if changed else {}),
                }
            )
        finally:
            self._closed = True

    def finish(
        self,
        rows: list[dict],
        summary: dict,
        details: dict | None = None,
        *,
        complete: bool = True,
    ) -> tuple[list[dict], dict, dict]:
        """Seal actual output. An intentional incomplete result is never served as a replay."""
        if self._closed:
            raise ValueError("harness run already finished")
        try:
            self._reconcile(rows)
        except (TypeError, ValueError) as exc:
            self._fail(str(exc))
            raise
        row_data = _rows_bytes(rows)
        summary_data = canonical_json(summary) + b"\n"
        artifacts = {"rows.jsonl": _sha(row_data), "summary.json": _sha(summary_data)}
        if self.folder:
            _write_new(self.folder / "rows.jsonl", row_data)
            _write_new(self.folder / "summary.json", summary_data)
            for name in self._files[2:]:
                artifacts[name] = _file_sha(self.folder / name)
            expected_files = {*self._files, "run.json"}
            if self._journal is not None:
                expected_files.add(Path(self._journal.name).name)
            if {p.name for p in self.folder.iterdir()} != expected_files:
                raise ValueError("unexpected file in reserved harness folder")
        current = _capture(
            self._problem, self._inputs["arm"], self._inputs["seed"], self._settings
        )
        if current != self._inputs:
            changed = {
                key: [self._inputs[key], current[key]]
                for key in _INPUT_FIELDS
                if current[key] != self._inputs[key]
            }
            for key in ("engine_sha256", "dependency_sha256"):
                before, after = self._inputs[key], current[key]
                diffs = {
                    name: [before.get(name), after.get(name)]
                    for name in sorted(before.keys() | after.keys())
                    if before.get(name) != after.get(name)
                }
                if diffs:
                    changed[key] = diffs
            self._fail("run inputs changed during the analytical run", changed)
            names = sorted(
                [
                    *changed.get("engine_sha256", {}),
                    *changed.get("dependency_sha256", {}),
                ]
            )
            raise ValueError(
                "run inputs changed during the analytical run: "
                + ", ".join(sorted(changed))
                + (" (" + ", ".join(names) + ")" if names else "")
            )
        record = {
            **(details or {}),
            "artifact_sha256": artifacts,
            "observations": {
                "count": len(self._receipts),
                "observed_sha256": self._journal_hash.hexdigest(),
                "native_acq_eval_ids": list(self._late_acq),
            },
            "provenance": {
                **self._inputs,
                "source_run_id": self.source_run_id,
                "status": "complete" if complete else "incomplete",
            },
        }
        record["record_sha256"] = _digest(record)
        self._close_journal(remove=complete)
        self._replace_claim(record)
        self._closed = True
        return rows, summary, record


def begin_harness_run(
    problem: Any,
    *,
    arm: str,
    seed: int,
    settings: dict,
    out: str | Path | None = None,
    extra_files: Sequence[str] = (),
) -> HarnessRun:
    """Fingerprint analytical inputs, reserve output or return an authenticated completed run.

    Enter as a context manager. Pass any arm-specific settings (including budgets and
    model conventions) before the first solve. The output folder may also contain
    explicitly named records the arm writes while running.
    """
    extra = tuple(extra_files)
    vehicle_journal = "constraint_vectors.jsonl"
    allowed_journal = False
    if vehicle_journal in extra:
        from sketch2sim.optim.engine.backbone import VEHICLE_CONSTRAINT_POLICY
        from sketch2sim.optim.engine.harness.multiobjective import VEHICLE_SAFETY

        optimizer = settings.get("optimizer")
        cap = (
            optimizer.get("backbone_evals_per_run")
            if isinstance(optimizer, Mapping)
            else None
        )
        allowed_journal = (
            problem is VEHICLE_SAFETY
            and settings.get("constraint_policy") == VEHICLE_CONSTRAINT_POLICY
            and settings.get("solve_budget") == 400
            and settings.get("phase_range") == [0, 3]
            and type(seed) is int
            and seed in range(5)
            and type(cap) is int
            and cap in (11, 25, 50)
            and optimizer.get("solve_budget") == 400
            and optimizer.get("seed") == seed
            and (seed != 0 or cap == 50)
            and arm == f"vehicle_sequence_{cap}"
        )
    if not all(
        isinstance(name, str)
        and (
            re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*\.json", name)
            or (allowed_journal and name == vehicle_journal)
        )
        for name in extra
    ) or len({name.casefold() for name in ("run.json", *_STANDARD, *extra)}) != 3 + len(
        extra
    ):
        raise ValueError("invalid extra harness artifact names")
    return HarnessRun(
        problem,
        arm,
        seed,
        settings,
        None if out is None else Path(out).absolute(),
        extra,
    )
