"""Configurable AI provider abstraction for medical report summarization."""
import base64
from dataclasses import dataclass
import json
import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppError, BadRequestError
from app.services.report_processor import ExtractedReportContent

log = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {
    "en": "English",
    "mr": "Marathi",
}

DEFAULT_DISCLAIMERS = {
    "en": (
        "This AI-generated summary is for informational purposes only and is not a medical "
        "diagnosis or prescription. Please review this report with a qualified doctor."
    ),
    "mr": (
        "हा AI-निर्मित सारांश केवळ माहितीसाठी आहे आणि तो वैद्यकीय निदान किंवा औषधोपचार नाही. "
        "कृपया हा अहवाल पात्र डॉक्टरांकडून तपासून घ्या."
    ),
}


class AIProviderError(AppError):
    """Raised when the configured AI provider fails or returns invalid output."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(status_code, message)


@dataclass(frozen=True)
class StructuredParameter:
    name: str
    value: str | None
    unit: str | None
    reference_range: str | None
    status: str  # normal | low | high | abnormal | unknown


@dataclass(frozen=True)
class StructuredReportAnalysis:
    report_overview: str
    report_type: str
    important_parameters: list[StructuredParameter]
    normal_values: list[str]
    abnormal_values: list[str]
    reference_ranges: list[str]
    simple_explanation: str
    questions_for_doctor: list[str]
    disclaimer: str
    model_name: str
    model_version: str


def _build_prompt(language: str, report_title: str, category_name: str | None) -> str:
    lang_name = SUPPORTED_LANGUAGES[language]
    return (
        "You are a careful medical report summarization assistant. "
        f"Generate an accurate, patient-friendly informational summary in {lang_name} "
        "(keeping standard medical parameter names and units accurate).\n\n"
        f"Report title: {report_title}\n"
        f"Report category: {category_name or 'Unknown'}\n\n"
        "STRICT SAFETY RULES:\n"
        "1. Do NOT diagnose any disease or condition.\n"
        "2. Do NOT prescribe medicines or recommend starting, stopping, or changing medication.\n"
        "3. Do NOT present uncertain interpretations as facts; state clearly if a value is unclear or missing.\n"
        "4. Clearly state that this summary is informational only and must be reviewed by a qualified doctor.\n\n"
        "Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "report_overview": "Brief 2-3 sentence overview of the report",\n'
        '  "report_type": "Detected type of medical report",\n'
        '  "important_parameters": [\n'
        "    {\n"
        '      "name": "Parameter name",\n'
        '      "value": "Measured value as string or null",\n'
        '      "unit": "Unit or null",\n'
        '      "reference_range": "Reference range or null",\n'
        '      "status": "normal | low | high | abnormal | unknown"\n'
        "    }\n"
        "  ],\n"
        '  "normal_values": ["Parameter: value (unit) - within reference range"],\n'
        '  "abnormal_values": ["Parameter: value (unit) - outside reference range"],\n'
        '  "reference_ranges": ["Parameter: reference range"],\n'
        '  "simple_explanation": "Plain-language explanation of what the parameters measure without diagnosing",\n'
        '  "questions_for_doctor": ["Helpful question 1", "Helpful question 2"],\n'
        '  "disclaimer": "Informational-only notice advising review by a qualified doctor"\n'
        "}"
    )


def _normalize_flag(raw: Any) -> str:
    val = str(raw or "unknown").strip().lower()
    if val in {"normal", "low", "high", "abnormal", "unknown"}:
        return val
    return "unknown"


def _as_str_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if item is not None and str(item).strip()]


def _parse_ai_json(
    raw_text: str,
    *,
    language: str,
    model_name: str,
    model_version: str,
) -> StructuredReportAnalysis:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        raise AIProviderError("AI provider returned an unreadable summary format") from None

    if not isinstance(data, dict):
        raise AIProviderError("AI provider returned an unexpected summary structure")

    params: list[StructuredParameter] = []
    raw_params = data.get("important_parameters")
    if isinstance(raw_params, list):
        for item in raw_params[:100]:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            if not name:
                continue
            params.append(
                StructuredParameter(
                    name=name[:150],
                    value=str(item["value"]).strip()[:255] if item.get("value") is not None else None,
                    unit=str(item["unit"]).strip()[:40] if item.get("unit") is not None else None,
                    reference_range=(
                        str(item["reference_range"]).strip()[:255]
                        if item.get("reference_range") is not None
                        else None
                    ),
                    status=_normalize_flag(item.get("status")),
                )
            )

    overview = str(data.get("report_overview") or "").strip()
    explanation = str(data.get("simple_explanation") or "").strip()
    if not overview and not explanation:
        raise AIProviderError("AI provider returned an empty summary")

    disclaimer = str(data.get("disclaimer") or "").strip() or DEFAULT_DISCLAIMERS[language]
    return StructuredReportAnalysis(
        report_overview=overview,
        report_type=str(data.get("report_type") or "Medical Report").strip(),
        important_parameters=params,
        normal_values=_as_str_list(data.get("normal_values")),
        abnormal_values=_as_str_list(data.get("abnormal_values")),
        reference_ranges=_as_str_list(data.get("reference_ranges")),
        simple_explanation=explanation,
        questions_for_doctor=_as_str_list(data.get("questions_for_doctor")),
        disclaimer=disclaimer,
        model_name=model_name,
        model_version=model_version,
    )


def _call_gemini(
    *,
    api_key: str,
    model: str,
    base_url: str,
    timeout: int,
    prompt: str,
    content: ExtractedReportContent,
) -> str:
    root = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    url = f"{root}/models/{model}:generateContent"

    parts: list[dict[str, Any]] = [{"text": prompt}]
    if content.extracted_text:
        parts.append({"text": f"REPORT TEXT:\n{content.extracted_text}"})
    elif content.raw_bytes:
        parts.append(
            {
                "inline_data": {
                    "mime_type": content.mime_type,
                    "data": base64.b64encode(content.raw_bytes).decode("ascii"),
                }
            }
        )

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
            )
    except httpx.TimeoutException:
        raise AIProviderError("AI provider request timed out", status_code=504) from None
    except httpx.HTTPError:
        raise AIProviderError("Unable to reach AI provider", status_code=502) from None

    if resp.status_code in (401, 403):
        log.warning("Gemini API authentication failed with HTTP %s", resp.status_code)
        raise AIProviderError(
            "AI provider authentication failed. Please verify AI_API_KEY.",
            status_code=502,
        )
    if resp.status_code == 429:
        raise AIProviderError("AI provider rate limit reached; please try again shortly", status_code=503)
    if resp.status_code >= 400:
        log.warning("Gemini API returned HTTP %s", resp.status_code)
        raise AIProviderError("AI provider rejected the analysis request", status_code=502)

    body = resp.json()
    candidates = body.get("candidates") or []
    if not candidates:
        raise AIProviderError("AI provider returned no summary candidates")
    cand_parts = candidates[0].get("content", {}).get("parts") or []
    text = "".join(str(p.get("text") or "") for p in cand_parts).strip()
    if not text:
        raise AIProviderError("AI provider returned an empty response")
    return text


def _call_openai(
    *,
    api_key: str,
    model: str,
    base_url: str,
    timeout: int,
    prompt: str,
    content: ExtractedReportContent,
) -> str:
    root = (base_url or "https://api.openai.com/v1").rstrip("/")
    url = f"{root}/chat/completions"

    user_content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    if content.extracted_text:
        user_content.append({"type": "text", "text": f"REPORT TEXT:\n{content.extracted_text}"})
    elif content.raw_bytes and content.mime_type.startswith("image/"):
        b64 = base64.b64encode(content.raw_bytes).decode("ascii")
        user_content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{content.mime_type};base64,{b64}"},
            }
        )
    else:
        raise BadRequestError(
            "Scanned PDFs without selectable text require a multimodal provider such as Gemini"
        )

    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "user", "content": user_content}],
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            )
    except httpx.TimeoutException:
        raise AIProviderError("AI provider request timed out", status_code=504) from None
    except httpx.HTTPError:
        raise AIProviderError("Unable to reach AI provider", status_code=502) from None

    if resp.status_code == 429:
        raise AIProviderError("AI provider rate limit reached; please try again shortly", status_code=503)
    if resp.status_code >= 400:
        log.warning("OpenAI-compatible API returned HTTP %s", resp.status_code)
        raise AIProviderError("AI provider rejected the analysis request", status_code=502)

    body = resp.json()
    choices = body.get("choices") or []
    if not choices:
        raise AIProviderError("AI provider returned no summary choices")
    text = str(choices[0].get("message", {}).get("content") or "").strip()
    if not text:
        raise AIProviderError("AI provider returned an empty response")
    return text


def generate_report_summary(
    *,
    content: ExtractedReportContent,
    language: str,
    report_title: str,
    category_name: str | None,
) -> StructuredReportAnalysis:
    """Call the configured backend AI provider to generate a structured report summary."""
    if language not in SUPPORTED_LANGUAGES:
        raise BadRequestError("Unsupported summary language. Choose 'en' (English) or 'mr' (Marathi)")

    settings = get_settings()
    api_key = settings.resolved_ai_api_key()
    if not api_key:
        raise AIProviderError(
            "AI summary service is not configured. Set AI_API_KEY in the backend .env file.",
            status_code=503,
        )

    provider = (settings.ai_provider or "gemini").strip().lower()
    model = (settings.ai_model or "gemini-3.5-flash-lite").strip()
    prompt = _build_prompt(language, report_title, category_name)

    if provider == "gemini":
        raw = _call_gemini(
            api_key=api_key,
            model=model,
            base_url=settings.ai_base_url,
            timeout=settings.ai_timeout_seconds,
            prompt=prompt,
            content=content,
        )
        return _parse_ai_json(raw, language=language, model_name="gemini", model_version=model)

    if provider == "openai":
        raw = _call_openai(
            api_key=api_key,
            model=model,
            base_url=settings.ai_base_url,
            timeout=settings.ai_timeout_seconds,
            prompt=prompt,
            content=content,
        )
        return _parse_ai_json(raw, language=language, model_name="openai", model_version=model)

    raise AIProviderError(f"Unsupported AI_PROVIDER '{provider}'", status_code=503)
