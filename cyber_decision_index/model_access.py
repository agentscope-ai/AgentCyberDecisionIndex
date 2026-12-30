"""Anonymous preflight for the sole community submission route."""

import re
from urllib.parse import quote

import httpx

HUB = "https://huggingface.co"
PART = r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,95}"
WEIGHTS = (
    ".safetensors",
    ".bin",
    ".gguf",
    ".pt",
    ".pth",
    ".ckpt",
    ".h5",
    ".msgpack",
    ".onnx",
    ".npz",
)


def validate_pin(model, revision):
    if (
        not isinstance(model, str)
        or not re.fullmatch(f"{PART}/{PART}", model)
        or ".." in model
        or "--" in model
        or model.endswith(".git")
    ):
        raise ValueError("Use the public Hugging Face owner/model as --model")
    if not isinstance(revision, str) or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Use the full 40-character model commit as --revision")


def check_model(model, revision):
    validate_pin(model, revision)
    try:
        with httpx.Client(timeout=30) as client:
            response = client.get(
                f"{HUB}/api/models/{model}/revision/{revision}", params={"blobs": "true"}
            )
            response.raise_for_status()
            info = response.json()
            if (
                info.get("id") != model
                or info.get("sha") != revision
                or info.get("private") is not False
                or info.get("gated") is not False
                or info.get("disabled")
            ):
                raise ValueError("Require an exact public, ungated HF model revision")
            files = []
            for item in info.get("siblings") or []:
                filename = item["rfilename"]
                if (
                    filename.lower().endswith(WEIGHTS)
                    and item.get("size", 0) > 0
                    and not any(part in ("", ".", "..") for part in filename.split("/"))
                ):
                    files.append((item["size"], filename))
            if not files:
                raise ValueError("No recognized weights in this HF revision")
            # Probe the largest candidate without downloading tensors or sending credentials.
            filename = quote(max(files)[1], safe="/")
            url = httpx.URL(f"{HUB}/{model}/resolve/{revision}/{filename}")
            for _ in range(5):
                head = client.head(url)
                if not head.is_redirect:
                    head.raise_for_status()
                    break
                url = url.join(head.headers["location"])
                if (
                    url.scheme != "https"
                    or url.userinfo
                    or url.port is not None
                    or not (
                        url.host in ("huggingface.co", "hf.co")
                        or url.host.endswith((".huggingface.co", ".hf.co"))
                    )
                ):
                    raise ValueError("Unexpected HF weight redirect")
            else:
                raise ValueError("Too many HF redirects")
    except httpx.HTTPError as exc:
        raise ValueError(
            "Anonymous HF model or weight check failed. Verify access and retry."
        ) from exc
    return f"{HUB}/{model}/tree/{revision}"
