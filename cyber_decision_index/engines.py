"""SystemOne over HTTP, or a locally installed Python engine."""

import os
from importlib import import_module
from ipaddress import ip_address

import httpx

from .failures import classify


class Temporary(Exception):
    """Retryable service failure with a coarse reason code."""


class Unsupported(Exception):
    """The engine cannot handle this request, e.g. due to a context limit."""


class Rejected(Exception):
    """A terminal, reviewable rejection with a redacted reason code."""


LOCAL_HTTP_TIMEOUT = 600


def is_loopback(host):
    if host.rstrip(".").lower() == "localhost":
        return True
    try:
        addr = ip_address(host)
    except ValueError:
        return False
    return (getattr(addr, "ipv4_mapped", None) or addr).is_loopback


def resolve_config(config):
    """Bind the local default before hashing a run or signing an audit."""
    if not config or config["engine"] != "http":
        return config
    options = config["options"]
    if "timeout" in options or not is_loopback(httpx.URL(options.get("base_url", "")).host):
        return config
    return {**config, "options": {**options, "timeout": str(LOCAL_HTTP_TIMEOUT)}}


class HTTP:
    def __init__(
        self, model, base_url, timeout=None, image_transport="image_url", served_model_name=None
    ):
        if image_transport not in ("image_url", "assets"):
            raise ValueError("Use image_transport=image_url or image_transport=assets")
        self.image_transport = image_transport
        url = httpx.URL(base_url)
        if (
            url.scheme not in ("http", "https")
            or not url.host
            or url.userinfo
            or url.query
            or url.fragment
        ):
            raise ValueError("Use a plain server URL and pass credentials through CDI_API_KEY")
        if timeout is None:
            timeout = LOCAL_HTTP_TIMEOUT if is_loopback(url.host) else 120
        if served_model_name is not None and (
            not served_model_name.strip() or not served_model_name.isprintable()
        ):
            raise ValueError("Invalid serving alias")
        self.model = served_model_name or model
        token = os.getenv("CDI_API_KEY")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.client = httpx.Client(
            base_url=base_url,
            headers=headers,
            timeout=float(timeout),
            trust_env=not is_loopback(url.host),
        )

    def __call__(self, state, questions):
        payload = {"model": self.model, "state": state, "questions": questions}
        if self.image_transport == "assets" and isinstance(state, list):
            text, image = state
            uri = image["image_url"]["url"]
            prefix, sep, encoded = uri.partition(";base64,")
            fmt = prefix.removeprefix("data:image/")
            if not sep or prefix != "data:image/" + fmt or fmt not in ("png", "jpeg", "webp"):
                raise ValueError("Expected an inline screenshot")
            ref = "__cdi_image_0__"
            if ref in text["text"] or ref in str(questions):
                raise ValueError("Ambiguous image reference")
            payload["state"] = [text["text"], {"image": ref}]
            payload["assets"] = {ref: {"format": fmt, "type": "image", "data_base64": encoded}}
        response = self.client.post("/v1/systemone", json=payload)
        if response.is_error:
            try:
                failure = response.json()
            except ValueError:
                failure = None
            reason = classify(
                response.status_code,
                failure,
                openrouter=response.request.url.host == "openrouter.ai",
            )
            if reason == "image_moderation_unavailable":
                raise Temporary(reason)
            if reason == "region_unavailable":
                raise RuntimeError("Model unavailable in this region. Check the deployment.")
            if reason:
                raise Rejected(reason)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict):
            raise TypeError("Expected a response object")
        if body.get("model", self.model) != self.model:
            raise RuntimeError("Unexpected response model. Check the deployment before resuming.")
        return body

    def close(self):
        self.client.close()


def build(config):
    name = config["engine"]
    if name == "http":
        factory = HTTP
    else:
        module, symbol = name.split(":", 1)
        factory = getattr(import_module(module), symbol)
    options = dict(config["options"])
    options.pop("image_policy", None)
    return factory(model=config["model"], **options)
