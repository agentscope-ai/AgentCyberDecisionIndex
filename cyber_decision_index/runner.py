"""Append-only receipts shared by live evaluation, resume and offline review."""

import base64
import json
import math
import platform
import re
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx

from . import engines, vision
from .failures import REVIEWABLE, classify, safety_count
from .metric_versions import VERSION_BY_POLICY, resolve
from .probability import distribution
from .profile import validate_profile
from .protocol import availability, identity, protocol, receipt_stats, runtime
from .scoring import SCORING_POLICY, score
from .suite import Suite, digest, question


def write(path: Path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def infer(engine, request, *, record_failures=False):
    started = perf_counter()
    name, prompt = question(request)
    try:
        response = engine(request["state"], request["questions"])
        answer = response["answers"][name]
        if isinstance(answer, dict):
            # SystemOne can report a per-question failure inside an HTTP 200.
            if answer.get("error") or answer.get("finish_reason"):
                reason = classify(200, answer)
                if reason == "image_moderation_unavailable":
                    raise engines.Temporary(reason)
                if reason:
                    raise engines.Rejected(reason)
                if answer.get("error"):
                    raise ValueError("Unexpected question error")
            if answer.get("type") == "refusal" or answer.get("refusal"):
                raise engines.Rejected("model_refusal")
        choice = answer["choice"]
        if answer.get("type", "choice") != "choice" or choice not in prompt["criteria"]:
            raise ValueError("Invalid choice")
        result = {"status": "ok", "choice": choice}
        if "probabilities" in answer:
            result["probabilities"] = distribution(answer["probabilities"], prompt["criteria"])
    except engines.Temporary as exc:
        if str(exc) != "image_moderation_unavailable":
            raise ValueError("Unknown service failure") from exc
        result = {"status": "error", "reason": str(exc)}
    except engines.Unsupported:
        result = {"status": "unsupported", "reason": "context_limit"}
    except engines.Rejected as exc:
        if str(exc) not in REVIEWABLE:
            raise ValueError("Unknown rejection reason") from exc
        result = {"status": "unsupported", "reason": str(exc)}
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code in (401, 402, 404) and not record_failures:
            raise ValueError(f"HTTP {code}: check server URL, model and credentials") from exc
        result = {"status": "error", "reason": f"http_{code}"}
    except httpx.ConnectError as exc:
        if not record_failures:
            raise ValueError("Cannot connect to the server. Check the URL and resume.") from exc
        result = {"status": "error", "reason": "ConnectError"}
    except (httpx.RequestError, KeyError, TypeError, ValueError) as exc:
        result = {"status": "error", "reason": type(exc).__name__}
    result["elapsed_ms"] = round((perf_counter() - started) * 1000, 3)
    return result


def replay(
    path: Path,
    suite: Suite,
    run_id: str,
    *,
    reasons=None,
    image_policy="native",
    image_dirs=None,
    probabilities=None,
):
    """Check every receipt against the pinned prompt and run identity."""
    choices, statuses = {}, {}
    if not path.exists():
        return choices, statuses
    with path.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            base = {"run_id", "benchmark", "id", "request_sha256", "status", "elapsed_ms"}
            fields = base | ({"choice"} if row.get("status") == "ok" else {"reason"})
            if row.get("status") == "ok" and "probabilities" in row:
                fields.add("probabilities")
            if "image" in row:
                fields.add("image")
            if (
                set(row) != fields
                or type(row["elapsed_ms"]) not in (int, float)
                or not math.isfinite(row["elapsed_ms"])
                or row["elapsed_ms"] < 0
            ):
                raise ValueError("Invalid receipt fields")
            if row["status"] == "error" and not re.fullmatch(r"[a-zA-Z0-9_]{1,64}", row["reason"]):
                raise ValueError("Invalid error code")
            key = (row["benchmark"], row["id"])
            request = suite.requests.get(key)
            if (
                request is None
                or row["run_id"] != run_id
                or row["request_sha256"] != digest(request)
            ):
                raise ValueError(f"Unknown or mismatched request: {key}")
            if "_image_sha256" in request:
                _, _, expected = vision.prepare(
                    (image_dirs[key] if image_dirs is not None else suite.images),
                    request["_image_sha256"],
                    image_policy,
                )
                if row.get("image") != expected:
                    raise ValueError("Mismatched screenshot evidence")
            elif "image" in row:
                raise ValueError("Unexpected screenshot evidence")
            if key in statuses and statuses[key] != "error":
                raise ValueError(f"Repeated final result: {key}")
            status = row["status"]
            if status == "ok":
                if row["choice"] not in question(request)[1]["criteria"]:
                    raise ValueError(f"Invalid choice: {key}")
                choices[key] = row["choice"]
                if "probabilities" in row:
                    vector = distribution(row["probabilities"], question(request)[1]["criteria"])
                    if probabilities is not None:
                        probabilities[key] = vector
            elif status not in ("error", "unsupported") or "choice" in row:
                raise ValueError(f"Invalid result: {key}")
            if status == "unsupported" and reasons is not None:
                reasons[key] = row.get("reason", "unspecified")
            statuses[key] = status
    return choices, statuses


def environment(suite, out, config):
    env, path = out / "environment.json", out / "results.jsonl"
    fingerprint = suite.fingerprint
    if env.exists():
        saved = json.loads(env.read_bytes())
        if "execution" in saved:
            execution = saved["execution"]
            if (
                not isinstance(execution, dict)
                or set(execution) != {"runtime", "id", "protocol"}
                or not isinstance(execution["runtime"], dict)
                or not re.fullmatch("[0-9a-f]{32}", execution["id"])
            ):
                raise ValueError("Invalid execution metadata")
            # The previous kit differs only in how these two Public rubrics
            # were packaged. Replay its receipts without mixing inference runs.
            expected = protocol()
            if config is None and execution["runtime"].get("toolkit") == "0.3.13":
                expected["toolkit_version"] = "0.3.13"
            if execution["protocol"] != expected or (
                config is not None and execution["runtime"] != runtime()
            ):
                raise ValueError("Protocol or inference environment changed. Start a fresh run.")
        if set(saved) - {"execution"} != {"config", "suite", "python"} or (
            set(saved["config"]) - {"profile"}
        ) != {
            "engine",
            "revision",
            "model",
            "options",
        }:
            raise ValueError("Unexpected environment fields")
        if saved["suite"] != fingerprint or (config is not None and config != saved["config"]):
            raise ValueError(
                "Suite or model configuration changed. Choose a fresh output directory."
            )
    elif config is not None and not path.exists():
        out.mkdir(parents=True, exist_ok=True)
        saved = {
            "suite": fingerprint,
            "config": config,
            "python": platform.python_version(),
            "execution": {"runtime": runtime(), "id": uuid4().hex, "protocol": protocol()},
        }
    else:
        raise ValueError("Missing environment.json")
    if "profile" in saved["config"]:
        validate_profile(saved["config"]["profile"])
    return saved


def run_batch(suite, engine, file, run_id, choices, statuses, reasons, image_policy, probabilities):
    # Keep paired requests separate and avoid label-correlated source ordering.
    for key in sorted(suite.requests, key=digest):
        request = suite.requests[key]
        if statuses.get(key) in ("ok", "unsupported"):
            continue
        receipt = {
            "run_id": run_id,
            "benchmark": key[0],
            "id": key[1],
            "request_sha256": digest(request),
        }
        if "_image_sha256" in request:
            h = request["_image_sha256"]
            fmt, data, receipt["image"] = vision.prepare(suite.images, h, image_policy)
            uri = f"data:image/{fmt};base64," + base64.b64encode(data).decode("ascii")
            request = {
                **request,
                "state": [
                    {"type": "text", "text": request["state"]},
                    {"type": "image_url", "image_url": {"url": uri}},
                ],
            }
        result = infer(engine, request)
        file.write(json.dumps({**receipt, **result}) + "\n")
        statuses[key] = result["status"]
        if result["status"] == "unsupported":
            reasons[key] = result["reason"]
        if result["status"] == "ok":
            choices[key] = result["choice"]
            if "probabilities" in result:
                probabilities[key] = result["probabilities"]
        if len(statuses) % 250 == 0:
            print(f"{len(statuses)} requests, {len(choices)} answered", file=sys.stderr)


def validate_attempts(suite, choices, statuses, reasons):
    if "error" in statuses.values() or not REVIEWABLE.issuperset(reasons.values()):
        raise ValueError("Retry errors or resolve unclassified failures before review")
    if not choices or not suite.requests.keys() <= statuses.keys():
        raise ValueError("Missing attempted requests")


def exception_counts(reasons):
    counts = {}
    for (name, _), code in reasons.items():
        counts.setdefault(name, Counter())[code] += 1
    return counts


def evaluate(
    suite: Suite,
    out: Path,
    config=None,
    *,
    rescore=True,
    check=False,
    scoring_policy=SCORING_POLICY,
):
    scoring_policy = resolve(scoring_policy)
    if config is not None and scoring_policy != SCORING_POLICY:
        raise ValueError("Non-published policies are for offline replay only")
    config = engines.resolve_config(config)
    saved = environment(suite, out, config)
    run_id = digest(saved)
    path = out / "results.jsonl"
    reasons, probabilities = {}, {}
    image_policy = vision.policy(saved["config"])
    choices, statuses = replay(
        path, suite, run_id, reasons=reasons, image_policy=image_policy, probabilities=probabilities
    )
    if config is not None:
        engine = engines.build(config)
        try:
            if not (out / "environment.json").exists():
                write(out / "environment.json", saved)
            (out / "scores.json").unlink(missing_ok=True)
            (out / "run-report.json").unlink(missing_ok=True)
            if len(statuses) < len(suite.requests):
                for version in VERSION_BY_POLICY.values():
                    (out / f"scores.metric-{version}.json").unlink(missing_ok=True)
            with path.open("a", encoding="utf-8", buffering=1) as file:
                run_batch(
                    suite,
                    engine,
                    file,
                    run_id,
                    choices,
                    statuses,
                    reasons,
                    image_policy,
                    probabilities,
                )
        finally:
            if hasattr(engine, "close"):
                engine.close()
    if not rescore:
        return dict(Counter(statuses.values()))
    if not path.exists():
        raise ValueError("Missing results.jsonl")
    summary = score(suite, choices, probabilities, scoring_policy=scoring_policy)
    summary.update(
        complete=len(statuses) == len(suite.requests) and "error" not in statuses.values(),
        run_id=run_id,
        image_policy=image_policy,
        model=saved["config"]["model"],
        statuses=Counter(statuses.values()),
        unattempted=summary["planned"] - len(statuses),
    )
    if reasons:
        summary["exceptions"] = Counter(reasons.values())
        summary["exceptions_by_benchmark"] = exception_counts(reasons)
        summary["safety_blocks"] = safety_count(reasons.values())
    scores = out / "scores.json"
    if scoring_policy != SCORING_POLICY and scoring_policy in VERSION_BY_POLICY:
        historical = out / f"scores.metric-{VERSION_BY_POLICY[scoring_policy]}.json"
        # An original r1 submission has only scores.json. A replay never overwrites it.
        if not check or historical.exists():
            scores = historical
    if check:
        if summary["scope"] != "public":
            raise ValueError("Review requires a complete Public submission")
        if any(
            not str(saved["config"].get(k) or "").strip() for k in ("model", "revision", "engine")
        ):
            raise ValueError("Missing model, revision or engine")
        validate_attempts(suite, choices, statuses, reasons)
        if summary["undefined_metrics"]:
            raise ValueError("Insufficient valid coverage to compute every benchmark")
        if json.loads(scores.read_bytes()) != summary:
            raise ValueError(f"Submitted {scores.name} does not match the replay")
    else:
        write(scores, summary)
        if scoring_policy == SCORING_POLICY:
            write(
                out / "run-report.json",
                {
                    "protocol": protocol(),
                    "configuration_id": identity(saved["config"]),
                    "run_id": run_id,
                    "replay_runtime": runtime(),
                    "attempts": receipt_stats(path),
                    "ranking_status": availability(summary),
                },
            )
    return summary


def score_predictions(suite: Suite, path: Path, *, scoring_policy=SCORING_POLICY):
    """Replay an independent export. This never creates submission evidence."""
    choices, probabilities, seen = {}, {}, set()
    with path.open(encoding="utf-8") as stream:
        for i, line in enumerate(stream, 1):
            row = json.loads(line)
            required = {"benchmark", "id", "choice"}
            if not isinstance(row, dict) or set(row) - {"probabilities"} != required:
                raise ValueError(f"Invalid prediction fields on line {i}")
            key = row["benchmark"], row["id"]
            if key not in suite.requests or key in seen:
                raise ValueError(f"Unknown or duplicate prediction on line {i}")
            seen.add(key)
            if row["choice"] is None:
                if "probabilities" in row:
                    raise ValueError(f"Distribution without a decision on line {i}")
                continue
            if row["choice"] not in question(suite.requests[key])[1]["criteria"]:
                raise ValueError(f"Unknown option on line {i}")
            choices[key] = row["choice"]
            if "probabilities" in row:
                probabilities[key] = row["probabilities"]
    if seen != suite.requests.keys():
        raise ValueError("Include every request exactly once, using null for a missing choice")
    return {
        **score(suite, choices, probabilities, scoring_policy=scoring_policy),
        "source": "offline_predictions",
    }
