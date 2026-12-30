"""Maintainer-only h20-1 execution and offline replay. No upload or listing."""

import argparse
import base64
import itertools
import json
import math
import os
import subprocess
import time
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

import httpx
from PIL import Image

from . import approval, engines, h20, protocol, review, runner, vision
from .measurement import stats, summarize
from .suite import digest, load


def require(x, msg):
    if not x:
        raise ValueError(msg)


def check_config(c):
    o = c["options"]
    url = httpx.URL(o.get("base_url", ""))
    require(
        c["engine"] == "http"
        and url.scheme == "http"
        and engines.is_loopback(url.host)
        and float(o.get("timeout", 0)) == 600
        and vision.policy(c) == "native"
        and c["profile"]["precision"].lower() in ("bf16", "bfloat16")
        and c["profile"]["quantization"].lower() == "none",
        "Use a loopback BF16 HTTP deployment, native images and timeout=600",
    )


def warm(engine):
    tests = []
    for i in range(20):
        key = "check"
        expected = "blue" if i < 16 or i % 2 == 0 else "red"
        state = "The sky is blue."
        if i >= 16:
            f = BytesIO()
            Image.new("RGB", (320, 240), expected).save(f, "PNG")
            state = image_state("Inspect the image.", f.getvalue(), "png")
        req = {
            "state": state,
            "questions": {
                key: {
                    "type": "choice",
                    "instructions": "What color is shown?",
                    "criteria": {"red": "Red", "blue": "Blue"},
                }
            },
        }
        r = runner.infer(engine, req)
        require(
            r["status"] == "ok" and (i < 16 or r["choice"] == expected),
            "Warm-up or two-color probe failed",
        )
        tests.append(r)
    return tests


def image_state(text, data, fmt):
    uri = f"data:image/{fmt};base64," + base64.b64encode(data).decode("ascii")
    return [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": uri}}]


@contextmanager
def monitor(gpu, path):
    stop = Event()
    errors = []

    def tick():
        def query(opt):
            return subprocess.check_output(
                ["nvidia-smi", "-i", gpu, opt, "--format=csv,noheader,nounits"],
                text=True,
                timeout=4,
            ).strip()

        info = query(
            "--query-gpu=uuid,name,memory.total,memory.used,power.limit,power.draw,clocks.sm,clocks.mem,temperature.gpu,utilization.gpu"
        )
        parts = info.split(", ")
        require(
            "\n" not in info
            and "H20" in parts[1]
            and float(parts[4]) == 500
            and 90000 <= float(parts[2]) <= 102400,
            "Check H20 identity, memory and power limit",
        )
        pids = query("--query-compute-apps=pid,used_memory")
        with path.open("a") as f:
            print(json.dumps({"utc": time.time(), "gpu": info, "processes": pids}), file=f)

    def collect():
        while not stop.wait(5):
            try:
                tick()
            except (ValueError, IndexError, OSError, subprocess.SubprocessError) as exc:
                errors.append(exc)
                return

    tick()
    thread = Thread(target=collect, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
        if errors:
            raise errors[0]
        tick()


def make_row(engine, bundle, b, k, run_id):
    req = bundle.requests[b, k]
    row = {"run_id": run_id, "benchmark": b, "id": k, "request_sha256": digest(req)}
    if "_image_sha256" in req:
        fmt, data, row["image"] = vision.prepare(bundle.images, req["_image_sha256"], "native")
        req = {**req, "state": image_state(req["state"], data, fmt)}
    return {**row, **runner.infer(engine, req, record_failures=True)}


def phase(root, name, jobs, bundles, session, engine):
    folder = root / name
    if engine:
        folder.mkdir(exist_ok=True)
    plan = {"session": session, "phase": name, "order": digest(jobs)}
    run_id = protocol.fingerprint(plan)
    manifest = folder / "pass.json"
    if engine and not manifest.exists():
        require(not (folder / "attempts.jsonl").exists(), "Missing pass identity")
        runner.write(manifest, plan)
    require(json.loads(manifest.read_bytes()) == plan, "Pass identity changed")
    file = folder / "attempts.jsonl"
    first, last = {}, {}
    index = {(b, k): s for s, b, k in jobs}
    require(len(index) == len(jobs), "Duplicate planned key")

    def accept(row):
        require(row["run_id"] == run_id, "Wrong phase or evaluation")
        b, k = row["benchmark"], row["id"]
        key = index[b, k], b, k
        if key not in first:
            require(key == jobs[len(first)], "Pass order mismatch")
            first[key] = row
        else:
            require(last[key]["status"] == "error", "Repeated final decision")
        last[key] = row

    if file.exists():
        with file.open() as stream:
            for row in map(json.loads, stream):
                accept(row)
    wall = folder / "seconds.jsonl"
    if engine and (len(last) < len(jobs) or any(r["status"] == "error" for r in last.values())):
        start = time.monotonic()
        try:
            with file.open("a", buffering=1) as out:
                for s, b, k in jobs:
                    if last.get((s, b, k), {}).get("status", "error") != "error":
                        continue
                    r = make_row(engine, bundles[s], b, k, run_id)
                    print(json.dumps(r, allow_nan=False), file=out)
                    accept(r)
                    if r["status"] == "error":
                        raise ValueError("Retryable failure. Resolve and resume the same pass")
        finally:
            with wall.open("a") as out:
                print(time.monotonic() - start, file=out)
    require(len(last) == len(jobs), "Incomplete pass")
    # Delegate schema, request, image, probability and retry checks to the receipt validator.
    from .suite import Suite

    sample = Suite({}, {(b, k): bundles[s].requests[b, k] for s, b, k in jobs}, {})
    reasons = {}
    choices, statuses = runner.replay(
        file,
        sample,
        run_id,
        reasons=reasons,
        image_dirs={(b, k): bundles[s].images for s, b, k in jobs},
    )
    runner.validate_attempts(sample, choices, statuses, reasons)
    if name == "pilot-0":
        require(len(choices) == len(jobs), "Resolve pilot exceptions before Full")
    intervals = list(map(float, wall.read_text().splitlines()))
    require(
        intervals and all(math.isfinite(x) and x > 0 for x in intervals),
        "Missing or invalid active time",
    )
    elapsed = sum(intervals)
    require(
        elapsed + 0.1
        >= sum(json.loads(line)["elapsed_ms"] for line in file.read_text().splitlines()) / 1000,
        "Inconsistent serial time",
    )
    return (first, last), {
        "pass_id": run_id,
        "wall_seconds": elapsed,
        "first": stats(first.values()),
        "attempts": protocol.receipt_stats(file),
        "sha256": sha256(file.read_bytes()).hexdigest(),
    }


def resource_summary(path, gpu):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    require(len(rows) >= 2, "Missing GPU samples")
    require(all(row["gpu"].split(", ")[0] == gpu for row in rows), "GPU UUID mismatch")
    gaps = [b["utc"] - a["utc"] for a, b in itertools.pairwise(rows)]
    require(min(gaps) >= 0, "GPU clock went backwards")
    return {
        "samples": len(rows),
        "max_interval_s": max(gaps),
        "review_intervals_over_15s": sum(g > 15 for g in gaps),
        "peak_memory_mib": max(float(r["gpu"].split(", ")[3]) for r in rows),
        "process_sets": len(
            {tuple(p.split(",")[0] for p in r["processes"].splitlines()) for r in rows}
        ),
        "sha256": sha256(path.read_bytes()).hexdigest(),
        "requires_operator_review": True,
    }


def run(a):
    engine = None
    from .model_access import validate_pin

    pub = load(a.public)
    conf = json.loads(a.config.read_bytes())
    check_config(conf)
    validate_pin(conf["model"], conf["revision"])
    bound = approval.binding(pub, a.submission, conf, maintainer=True)
    receipt = approval.verify(bound, a.approval, a.verification_key)
    _, config, (choices, _), probs = review.public_input(pub, a.submission, a.out)
    review.match_config(config, conf)
    require(
        bound == approval.binding(pub, a.submission, conf, maintainer=True), "Submission changed"
    )
    priv = load(a.private, private=True)
    bundles = {"public": pub, "private": priv}
    binding = {
        "approval": receipt,
        "config": protocol.identity(conf),
        "protocol": protocol.protocol(),
        "profile": h20.PROFILE,
    }
    file = a.out / "session.json"
    if not a.report_only:
        require(not os.environ.get("CDI_API_KEY"), "Run without credentials")
        binding.update(runtime=protocol.runtime(), gpu=a.gpu)
        if not file.exists():
            a.out.mkdir(mode=0o700, parents=True, exist_ok=False)
            runner.write(file, dict(binding, evaluation_id=uuid4().hex))
    session = json.loads(file.read_bytes())
    require(
        session.get("evaluation_id") and session.get("gpu"), "Missing evaluation or device identity"
    )
    require(all(session[k] == v for k, v in binding.items()), "Session or environment mismatch")
    if not a.report_only:
        engine = engines.build(conf)
    passes, meta = {}, {}
    try:
        if engine:
            runner.write(a.out / ("warm-" + uuid4().hex + ".json"), warm(engine))
        total = sum(s.manifest["scoring_units"] for s in bundles.values())
        for label, n, rep in [
            ("pilot", 128, 0),
            ("full", total, 0),
            ("repeat", 2000, 1),
            ("repeat", 2000, 2),
        ]:
            name = f"{label}-{rep}"
            jobs = h20.schedule(h20.select(pub, priv, n), rep)
            passes[name], meta[name] = phase(a.out, name, jobs, bundles, session, engine)
    finally:
        if engine:
            engine.close()
    return dict(
        session=session,
        phases=meta,
        full_gpu_hours_per_1000=meta["full-0"]["wall_seconds"] / 3600 * 1000 / total,
        **summarize(bundles, passes, choices, probs),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--public-run",
        dest="submission",
        type=Path,
        required=True,
        help="approved maintainer Public run",
    )
    for key in ("public", "private", "approval", "verification-key", "config", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--gpu", help="Exclusive H20 UUID")
    mode.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    log = args.out.parent / (args.out.name + "-gpu.jsonl")
    if args.report_only:
        result = run(args)
    else:
        require(args.gpu.startswith("GPU-"), "Use an H20 UUID, not a device ordinal")
        args.out.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with monitor(args.gpu, log):
            result = run(args)
    result["resource_review"] = resource_summary(log, result["session"]["gpu"])
    result["active_gpu_hours"] = sum(p["wall_seconds"] for p in result["phases"].values()) / 3600
    result["warmup_runs"] = len(list(args.out.glob("warm-*.json")))
    require(result["warmup_runs"] > 0, "Missing warmup log")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
