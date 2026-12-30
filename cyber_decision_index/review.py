"""Maintainer-only verification. Inference configuration always comes from the operator."""

import json
from collections import defaultdict

from .approval import binding, issue, verify
from .engines import resolve_config
from .failures import safety_count
from .profile import match_config
from .protocol import availability, identity, protocol, receipt_stats
from .runner import environment, evaluate, replay, validate_attempts, write
from .scoring import full_score
from .suite import Suite, digest, load
from .vision import policy


def sample(public, seed, exceptions):
    """Draw 10% of source families (at least ten) per benchmark, then add exceptions."""
    groups, selected = {}, {}
    for name, rows in public.labels.items():
        families = defaultdict(list)
        for family, members in rows:
            families[family].extend(key for key, _ in members)
        ranked = sorted(families, key=lambda f: digest([seed, name, f]))
        draw = set(ranked[: max(10, (len(ranked) + 9) // 10)])
        groups[name] = [keys for family, keys in families.items() if family in draw]
        selected[name] = [
            k
            for family, keys in families.items()
            if family in draw or exceptions.intersection(keys)
            for k in keys
        ]
    requests = {k: public.requests[k] for keys in selected.values() for k in keys}
    manifest = {"scope": "audit", "public": public.fingerprint, "sample": digest([seed, selected])}
    return Suite(manifest, requests, {}, public.images), groups


def answers(suite, path, probabilities=None):
    reasons = {}
    saved = environment(suite, path, None)
    choices, statuses = replay(
        path / "results.jsonl",
        suite,
        digest(saved),
        reasons=reasons,
        probabilities=probabilities,
        image_policy=policy(saved["config"]),
    )
    validate_attempts(suite, choices, statuses, reasons)
    return choices, reasons


def agreement(groups, submitted, reproduced):
    expected, missing = submitted
    actual, failures = reproduced
    differences = {
        key for key in missing.keys() | failures.keys() if missing.get(key) != failures.get(key)
    }
    random_keys = {k for units in groups.values() for keys in units for k in keys}
    audited = actual.keys() | failures.keys()
    added = audited - random_keys

    def mismatches(keys):
        return sum(k in differences or expected.get(k) != actual.get(k) for k in keys)

    extra_errors = mismatches(added)
    counts = {}
    for name, units in groups.items():
        matches = sum(
            all(expected.get(k) == actual.get(k) and k not in differences for k in keys)
            for keys in units
        )
        counts[name] = {"matched": matches, "sampled": len(units)}
    total = sum(len(units) for units in groups.values())
    matched = sum(row["matched"] for row in counts.values())
    rerun = (
        bool(differences)
        or bool(extra_errors)
        or not random_keys <= audited
        or matched / total < 0.98
        or any(row["matched"] / row["sampled"] < 0.95 for row in counts.values())
    )
    return {
        "benchmarks": counts,
        "matched": matched,
        "sampled": total,
        "exception_mismatches": len(differences),
        "exception_review": len(missing),
        "additional_requests": len(added),
        "additional_mismatches": extra_errors,
        "reviewed_requests": len(audited),
        "reviewed_mismatches": mismatches(audited),
        "next": "rerun_public" if rerun else "maintainer_review",
    }


def aggregate_report(result):
    """Only explicitly public fields may leave the combined score calculation."""
    fields = (
        "version",
        "scoring_policy",
        "metric_version",
        "scope",
        "units",
        "valid_units",
        "coverage",
        "planned",
        "answered",
        "scenes",
        "index",
    )

    def visible(scores):
        out = {k: scores[k] for k in fields}
        for field in ("ranking", "confidence"):
            part = scores[field]
            out[field] = None if part is None else {k: part[k] for k in ("index", "scenes")}
        out["ranking_status"] = availability(scores)
        return out

    return {**visible(result), "private": visible(result["private"])}


def public_input(public, submission, out):
    if out.resolve().is_relative_to(submission.resolve()) or submission.resolve().is_relative_to(
        out.resolve()
    ):
        raise ValueError("Use an independent maintainer run and configuration")
    if public.manifest["scope"] != "public":
        raise ValueError("Review requires the complete Public suite")
    summary = evaluate(public, submission, check=True)
    submitted = environment(public, submission, None)["config"]
    probs = {}
    return summary, submitted, answers(public, submission, probs), probs


def audit_report(suite, groups, original, out, seed, public_probs):
    observed = {}
    report = agreement(groups, original, answers(suite, out, observed))
    expected = public_probs.keys() & suite.requests.keys()
    common = observed.keys() & expected
    if expected or observed:
        report["probability_audit"] = {
            "submitted": len(expected),
            "reproduced": len(observed),
            "paired": len(common),
            "max_absolute_difference": max(
                (
                    abs(p - observed[k][label])
                    for k in common
                    for label, p in public_probs[k].items()
                ),
                default=None,
            ),
        }
        if common:
            from statistics import fmean

            deltas = [
                max(abs(p - observed[k][j]) for j, p in public_probs[k].items()) for k in common
            ]
            report["probability_audit"].update(
                mean_max_delta=fmean(deltas),
                over_1pp=sum(x > 0.01 for x in deltas),
                p95_max_delta=sorted(deltas)[(95 * len(deltas) - 1) // 100],
                argmax_set_changes=sum(
                    {j for j, p in public_probs[k].items() if p == max(public_probs[k].values())}
                    != {j for j, p in observed[k].items() if p == max(observed[k].values())}
                    for k in common
                ),
            )
        if expected != observed.keys():
            report["next"] = "rerun_public"
    return dict(report, seed=seed, sample_sha256=suite.fingerprint)


def identify(report, summary, config, suite, out, bound):
    report.update(
        protocol=protocol(),
        configuration_id=identity(config),
        maintainer_attempts=receipt_stats(out / "results.jsonl"),
        model=config["model"],
        revision=config["revision"],
        public_run=summary["run_id"],
        results_sha256=bound["evidence"]["results.jsonl"],
        maintainer_run=digest(environment(suite, out, None)),
        binding=bound,
    )
    return report


def check_claim(text, config, score):
    """Compare only public aggregate fields. Never run code from a PR."""
    from hashlib import sha256

    from .model_access import validate_pin
    from .proposal import field

    validate_pin(config["model"], config["revision"])
    line = text.strip()
    if "\n" in line or not line.startswith("| ") or not line.endswith(" |"):
        raise ValueError("Expected one Pending row")
    parts = line[2:-2].split(" | ")
    if len(parts) != 10 or not (
        parts[-1] == "Pending" or parts[-1].startswith("Pending ([predictions](")
    ):
        raise ValueError("Expected one Pending row")
    field(parts[0])
    field(parts[2])
    pin = config["revision"]
    if (
        parts[1] != f"[`{pin}`](https://huggingface.co/{config['model']}/tree/{pin})"
        or parts[3] != f"`{identity(config)}`"
    ):
        raise ValueError("Checkpoint or configuration does not match the Pending row")
    values = [
        f"{score['valid_units']:,} / {score['units']:,}",
        f"`{score['scoring_policy']}`",
        f"{score['index']:.6f}",
    ]
    for key in ("ranking", "confidence"):
        values.append("N/A" if score[key] is None else f"{score[key]['index']:.6f}")
    if parts[4:9] != values:
        raise ValueError("Public result differs from the Pending row. Resolve before signing.")
    return sha256(line.encode()).hexdigest()


def approve(public, submission, audit_dir, reviewer, signing_key, destination, *, claim=None):
    """Replay both sets of receipts before signing. Never execute the submitted engine."""
    saved = json.loads((audit_dir / "review.json").read_bytes())
    seed = saved.get("seed")
    if not isinstance(seed, str) or not seed.strip():
        raise ValueError("Expected a Public audit")
    summary, submitted, original, public_probs = public_input(public, submission, audit_dir)
    suite, groups = sample(public, seed, set(original[1]))
    config = environment(suite, audit_dir, None)["config"]
    match_config(submitted, config)
    bound = binding(public, submission, config, maintainer=claim is not None)
    report = audit_report(suite, groups, original, audit_dir, seed, public_probs)
    identify(report, summary, config, suite, audit_dir, bound)
    if report != saved:
        raise ValueError("Public audit does not match replayed evidence")
    if destination.resolve().is_relative_to(submission.resolve()):
        raise ValueError("Keep approval outside the submission")
    if claim is not None:
        from .profile import community

        community(submitted, operator=True)
        report["claim_sha256"] = check_claim(claim.read_text(encoding="utf-8"), submitted, summary)
    return issue(bound, report, reviewer, signing_key, destination)


def review(
    public,
    submission,
    out,
    config,
    *,
    seed=None,
    private_dir=None,
    approval=None,
    verification_key=None,
    maintainer=False,
):
    config = resolve_config(config)
    if not config:
        raise ValueError("Supply a maintainer configuration")
    if private_dir is not None:
        if seed is not None or approval is None or verification_key is None:
            raise ValueError(
                "Private requires --approval and --verification-key after Public review"
            )
    elif not seed or not seed.strip() or approval is not None or verification_key is not None:
        raise ValueError("Use a post-submission seed alone for a Public audit")
    bound = binding(public, submission, config, maintainer=maintainer)
    summary, submitted, original, public_probs = public_input(public, submission, out)
    match_config(submitted, config)
    if maintainer:
        from .profile import community

        community(submitted, operator=True)
    if bound != binding(public, submission, config, maintainer=maintainer):
        raise ValueError("Submission changed during review")
    if private_dir is None:
        suite, groups = sample(public, seed, set(original[1]))
        evaluate(suite, out, config, rescore=False)
        report = audit_report(suite, groups, original, out, seed, public_probs)
    else:
        approval_id = verify(bound, approval, verification_key)
        suite = load(private_dir, private=True)
        evaluate(suite, out, config, rescore=False)
        private_probs = {}
        choices, reasons = answers(suite, out, private_probs)
        report = full_score(
            public,
            original[0],
            suite,
            choices,
            public_probs=public_probs,
            private_probs=private_probs,
        )
        if report["undefined_metrics"] or report["private"]["undefined_metrics"]:
            raise ValueError("Insufficient Private coverage for a combined result")
        report = aggregate_report(report)
        report.update(
            public=summary,
            score_sources={
                "public": "maintainer" if maintainer else "submitted",
                "private": "maintainer",
                "full": "maintainer_public_plus_maintainer_private"
                if maintainer
                else "submitted_public_plus_maintainer_private",
            },
            public_attempts=receipt_stats(submission / "results.jsonl"),
            private_exceptions=len(reasons),
            public_exceptions=len(original[1]),
            safety_blocks=safety_count(original[1].values()) + safety_count(reasons.values()),
            approval_id=approval_id,
        )
    identify(report, summary, config, suite, out, bound)
    write(out / "review.json", report)
    return report
