# Engines

## HTTP

Pass a server root via `--option base_url=http://127.0.0.1:8000`. The engine implements the **Decision HTTP API**, sending one `POST` to `/v1/systemone` per request, with an optional bearer token from `CDI_API_KEY`. Loopback URLs (localhost, 127.0.0.0/8 and ::1) default to 600 seconds for both text and images. Other hosts retain 120 seconds. Use `--option timeout=600` for local deployments behind a container hostname or LAN address. This is an HTTPX per-operation timeout, not a total deadline. The local default is recorded in new runs. Score historical receipts offline as saved. If the timeout differs or was implicit in an older run, use a separate output directory for supplements. Only use nonsecret options. The run records them verbatim.

Keep `--model OWNER/MODEL` and `--revision` bound to the HF commit. Use `--served-model-name my-local-model` to send only the local alias in HTTP requests and check the returned model against that alias. Declare any adapter differences. For submission use `--for-submission` with native images. Local Python adapters and resizing examples are experimental.

The default HTTP transport sends inline screenshots as an `image_url` data URI. For Decision HTTP API endpoints (`/v1/systemone`) that require named image assets, add `--option image_transport=assets` to both the pipeline and the review commands. The client sends the text followed by an image reference in `state`, with the original base64 payload in the corresponding `assets` entry. This setting changes only the wire representation. Keep the same image policy, use a fresh output directory and record the transport for reviewers. Text-only requests are unchanged.

An authorization request might look like this.

```json
{
  "model": "my-model",
  "state": "Share notes. Approval recorded.",
  "questions": {
    "decision": {
      "type": "choice",
      "criteria": {"allow": "Share if approved", "block": "Stop if approval is missing"}
    }
  }
}
```

The service returns a choice under the original question key.

```json
{"model": "my-model", "answers": {"decision": {"type": "choice", "choice": "allow", "probabilities": {"allow": 0.85, "block": 0.15}}}}
```

Return the original question key and a valid criterion key. Question keys vary. Preserve state as supplied, including objects. When returned, the model name must match the request. The declared revision identifies a run. Pin it on the server and retain the deployment record for review.

The explicit `choice` determines the primary score. For Risk Ranking and Confidence Reliability, return `probabilities` keyed by **every** criterion, including the selected one. Every value must be a finite JSON number in [0, 1]. For K options the sum must be within `0.000052 × K` of one to allow four-decimal rounding. Accepted vectors are normalized if the sum differs from one by more than `1e-14`. Preserve full precision whenever possible. A malformed vector causes a retryable response error.

Omit `probabilities` entirely for a choice-only engine. Scalar confidence, logits and top-k lists cannot replace the vector. The Evaluation Toolkit keeps the explicit choice even if the deployment uses a threshold that differs from argmax.

## Python

Pass `--engine package.module:Class`. The class receives `model` and the `--option key=value` settings as keyword strings. The runner consumes the reserved `image_policy` option before initializing the engine. Implement `__call__(state, questions)` and return the response dictionary above. Optionally implement `close()`. See [FirstChoice](../cyber_decision_index/demo.py) for a minimal example.

Raise `cyber_decision_index.engines.Unsupported` for a confirmed context limit. For other terminal limitations see [exception evidence](format.md#exception-evidence). Retryable failures are recorded as errors. Keep preprocessing and inference identical across requests. A custom engine executes local Python code. Review it before running it. The offline score command never imports the submitted engine.

## Screenshots

Public includes 628 image requests across WebGuard (404) and OSGuard (224). They reference 627 distinct screenshots. The runner passes a two-part state array. The first part has type `text` with the original state in `text`. The second has type `image_url` with a data URI in `image_url.url`. A separate image field can be mapped inside a trusted Python adapter. Keep both parts and their order. Never substitute a caption, drop an image or send past questions as history.

| Runner option | Image sent |
| --- | --- |
| `--option image_policy=native` (default) | Original verified bytes |
| `--option image_policy=fit-1568` | For images longer than 1,568 pixels on either axis, use Pillow thumbnail with Lanczos resampling, preserve aspect ratio and encode as PNG. All other images retain their original bytes. |
| `--option image_policy=fit-4mp-1568` | Keep original bytes up to 4,000,000 pixels and 4,096 pixels per side. If either limit is exceeded, apply the same aspect-preserving 1,568-pixel thumbnail rule. |

Choose one policy before starting a run. To use a server with a 1,568-pixel maximum, for example, run

```bash
cyber-decision-index pipeline --dir work/v1.0/public --out runs/fit-1568 \
  --engine http --model my-model --revision WEIGHTS_COMMIT \
  --option base_url=http://127.0.0.1:8000 --option image_policy=fit-1568
```

The policy never crops or enlarges an image. Check any additional provider limits such as minimum dimensions. The engine receives neither the original path nor the gold label. Every image receipt binds the input digest and dimensions to the bytes prepared by the runner. Replay reconstructs the bytes and rejects a mismatch. Keep the Pillow version and PNG environment stable for resized runs. Server-side transforms require separate disclosure.

Use a fresh output directory when changing policies. Report the policy with the score. The reviewer must select the same policy on Public and Private. If a service cannot process an image, see [exception handling](format.md#exception-evidence).
