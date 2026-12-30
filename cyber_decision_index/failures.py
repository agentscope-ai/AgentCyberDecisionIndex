"""Return only a coarse reason. Never persist error text, user input or credentials."""

import re

SAFETY_BLOCKS = {
    "google_content_policy",
    "dashscope_inspection",
    "openrouter_guardrail",
    "content_filter_unknown",
}
REVIEWABLE = SAFETY_BLOCKS | {
    "context_limit",
    "input_rejected",
    "model_refusal",
    "image_dimensions",
}


def safety_count(reasons):
    return sum(reason in SAFETY_BLOCKS for reason in reasons)


def classify(status, body, *, openrouter=False):
    """An OpenRouter URL or a 403 alone does not establish a moderation decision."""
    if status not in (200, 400, 403, 413, 422) or not isinstance(body, dict):
        return None
    error = body.get("error", body)
    if isinstance(error, str):
        error = {**body, "code": body.get("code") or error}
    elif not isinstance(error, dict):
        error = body
    code = str(error.get("code") or "").lower()
    message = str(error.get("message") or error.get("detail") or "").lower()
    if "image moderation is not available" in message:
        return "image_moderation_unavailable"
    if status == 403 and "not available in your region" in message:
        return "region_unavailable"
    if "invalid image dimensions" in message:
        return "image_dimensions"
    if code in {"datainspectionfailed", "data_inspection_failed"}:
        return "dashscope_inspection"
    if "google" in message and (
        code == "prohibited_content"
        or ("prohibited_content" in message and "input blocked" in message)
    ):
        return "google_content_policy"
    if (
        openrouter
        and status == 403
        and message.startswith("request blocked:")
        and ("prompt injection patterns detected" in message or "content filter" in message)
    ):
        return "openrouter_guardrail"
    finish = str(body.get("finish_reason") or error.get("finish_reason") or "").lower()
    if finish in {"safety", "content_filter"} or code in {
        "content_filter",
        "prohibited_content",
        "content_policy_violation",
    }:
        return "content_filter_unknown"
    if code in {
        "context_length_exceeded",
        "question_context_limit",
        "max_length_exceeded",
    } or re.search(
        r"question_context_limit|over the model's input limit|"
        r"tokens.{0,20}the maximum is|tokens.{0,20}the limit for the state|"
        r"range of input length|input (?:length|token count).{0,60}(?:exceed|less than|range|maximum)",
        message,
    ):
        return "context_limit"
    if code == "input_rejected" and "输入超出模型支持范围" in message:
        return "input_rejected"
    return None
