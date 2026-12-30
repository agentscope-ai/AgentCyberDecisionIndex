"""Non-secret deployment declarations. Never passed as engine kwargs."""

from .vision import policy

FIELDS = {"engine_revision", "precision", "quantization", "context_window", "thinking", "decoding"}


def validate_profile(profile):
    if not isinstance(profile, dict) or profile.keys() != FIELDS:
        raise ValueError("Supply --profile with exactly " + ", ".join(sorted(FIELDS)))
    for key, value in profile.items():
        if key == "context_window":
            if type(value) is not int or value <= 0:
                raise ValueError("context_window must be a positive token count")
        elif not isinstance(value, str) or not value.strip():
            raise ValueError(f"Expected nonempty profile field {key}")


def match_config(submitted, operator):
    for config in (submitted, operator):
        validate_profile(config.get("profile"))
    for field in ("model", "revision", "engine"):
        if not operator[field].strip() or operator[field] != submitted[field]:
            raise ValueError(f"Maintainer {field} must match the submission")
    if policy(submitted) != policy(operator):
        raise ValueError("Maintainer image policy must match the submission")
    for name in sorted(FIELDS):
        if submitted["profile"][name] != operator["profile"][name]:
            raise ValueError(f"Deployment profile mismatch: {name}")

    def settings(config):
        options = dict(config["options"])
        options.pop("image_policy", None)
        if config["engine"] == "http":
            # The maintainer independently chooses the trusted route.
            options.pop("base_url", None)
            options.pop("timeout", None)
            options.pop("served_model_name", None)
            options.setdefault("image_transport", "image_url")
        return options

    if settings(submitted) != settings(operator):
        raise ValueError("Inference options differ from the submission")


def community(config, *, operator=False):
    """Check declarations only. Never load the engine named by a contributor."""
    import httpx

    from .engines import is_loopback, resolve_config

    validate_profile(config.get("profile"))
    if config["engine"] != "http" or policy(config) != "native":
        raise ValueError("Community submissions require HTTP and native images")
    opts = resolve_config(config)["options"]
    url = httpx.URL(opts.get("base_url", ""))
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.userinfo
        or url.query
        or url.fragment
    ):
        raise ValueError("Invalid community endpoint")
    if operator and not (
        url.scheme == "http" and is_loopback(url.host) and float(opts["timeout"]) == 600
    ):
        raise ValueError("Review on an isolated loopback HTTP service with timeout=600")
