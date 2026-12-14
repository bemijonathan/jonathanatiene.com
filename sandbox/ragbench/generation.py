from __future__ import annotations

import csv
import io
import json
import math
import os
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import httpx
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragbench import config
from ragbench.chunking import ChunkRecord
from ragbench.config import (
    canonical_json,
    generation_request_options,
    generation_cache_namespace,
    sha256_hex,
    system_prompt_sha256,
    response_schema_sha256,
)


class ViewItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=config.MAX_VIEW_ITEM_CHARS)
    support_quote: str = Field(min_length=1, max_length=config.MAX_VIEW_ITEM_CHARS)


class RetrievalViews(BaseModel):
    model_config = ConfigDict(extra="forbid")
    propositions: list[ViewItem] = Field(max_length=config.MAX_VIEW_ITEMS)
    questions: list[ViewItem] = Field(max_length=config.MAX_VIEW_ITEMS)


class GroqError(RuntimeError):
    pass


class GroqAuthError(GroqError):
    pass


class GroqCheckpointExit(GroqError):
    def __init__(self, wait_seconds: float):
        super().__init__(f"rate-limit wait {wait_seconds:.1f}s exceeds resume threshold")
        self.wait_seconds = wait_seconds


@dataclass
class LogicalAttempt:
    transport_attempts: int = 0
    rate_limit_waits: list[float] = field(default_factory=list)
    latency_s: float | None = None
    finish_reason: str | None = None
    response_id: str | None = None
    response_model: str | None = None
    system_fingerprint: str | None = None
    usage: dict[str, Any] | None = None
    output_data: dict[str, Any] | None = None
    validation_errors: list[str] = field(default_factory=list)
    transport_errors: list[str] = field(default_factory=list)
    pending: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "transport_attempts": self.transport_attempts,
            "rate_limit_waits": self.rate_limit_waits,
            "latency_s": self.latency_s,
            "finish_reason": self.finish_reason,
            "response_id": self.response_id,
            "response_model": self.response_model,
            "system_fingerprint": self.system_fingerprint,
            "usage": self.usage,
            "output_data": self.output_data,
            "validation_errors": self.validation_errors,
            "transport_errors": self.transport_errors,
            "pending": self.pending,
        }


def _parse_retry_after(headers: Any, fallback: float) -> float:
    raw = headers.get("retry-after")
    if raw:
        try:
            return float(str(raw).strip())
        except ValueError:
            return fallback
    for key in ("x-ratelimit-retry-requests", "x-ratelimit-tokens-used"):
        if headers.get(key) is not None:
            break
    return fallback


class GroqClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        timeout: float = config.GROQ_TIMEOUT_S,
        max_transport_attempts: int = config.GROQ_MAX_TRANSPORT_ATTEMPTS,
        transport=None,
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_transport_attempts = max_transport_attempts
        self._client = httpx.Client(timeout=timeout, transport=transport)

    def close(self) -> None:
        self._client.close()

    def _is_retryable_status(self, status: int) -> bool:
        return status in (408, 425, 429, 500, 502, 503, 504)

    @staticmethod
    def _schema_rejection_message(body: dict[str, Any]) -> str | None:
        try:
            error = body.get("error") or {}
        except AttributeError:
            return None
        if "invalid_request_error" not in str(error.get("type", "")):
            return None
        if str(error.get("code", "")) in ("json_validate_failed", "output_parse_failed"):
            return str(error.get("message") or error.get("code"))
        message = error.get("message") or ""
        if not isinstance(message, str):
            return None
        lowered = message.lower()
        if (
            "does not validate" in lowered
            or "failed to validate" in lowered
            or "failed to parse" in lowered
            or "parsing failed" in lowered
            or "does not match the expected schema" in lowered
            or "invalid json" in lowered
        ):
            return message
        return None

    def _fail_fast(self, status: int) -> None:
        if status in (401, 403):
            raise GroqAuthError(f"Groq rejected authentication/authorization (HTTP {status})")
        if status == 402:
            raise GroqError("Groq billing error (HTTP 402)")
        if status == 404:
            raise GroqError(f"Groq model {self.model!r} not found (HTTP 404)")

    def _post(self, payload: dict[str, Any], messages_meta: dict[str, Any]) -> LogicalAttempt:
        attempt = LogicalAttempt()
        for transport_try in range(1, self.max_transport_attempts + 1):
            attempt.transport_attempts = transport_try
            start = time.perf_counter()
            try:
                response = self._client.post(
                    config.GROQ_API_URL,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
            except httpx.TransportError as exc:
                elapsed = time.perf_counter() - start
                attempt.latency_s = elapsed
                name = type(exc).__name__
                attempt.transport_errors.append(f"{name}: {exc}")
                if transport_try == self.max_transport_attempts:
                    attempt.pending = True
                    return attempt
                backoff = min(30.0, (2 ** (transport_try - 1)) + random.uniform(0, 1.0))
                time.sleep(backoff)
                continue
            elapsed = time.perf_counter() - start
            attempt.latency_s = elapsed
            status = response.status_code
            if status == 400:
                try:
                    body = response.json()
                except (ValueError, OSError):
                    body = {}
                schema_message = self._schema_rejection_message(body)
                if schema_message is not None:
                    error = body.get("error") or {}
                    raw_failed = error.get("failed_generation")
                    attempt.finish_reason = "schema_error"
                    attempt.output_data = {"raw": raw_failed} if isinstance(raw_failed, str) else None
                    attempt.validation_errors.append(
                        f"Groq strict-schema rejection: {schema_message[:300]}"
                    )
                    return attempt
            if status == 200:
                body = response.json()
                attempt.finish_reason = body.get("choices", [{}])[0].get("finish_reason")
                choice = body.get("choices", [{}])[0]
                message = choice.get("message", {})
                content = message.get("content")
                attempt.output_data = {"raw": content} if isinstance(content, str) else None
                attempt.response_id = body.get("id")
                attempt.response_model = body.get("model")
                attempt.system_fingerprint = body.get("system_fingerprint")
                attempt.usage = body.get("usage") if isinstance(body.get("usage"), dict) else None
                return attempt
            if status == 429:
                wait = max(0.0, _parse_retry_after(response.headers, float(2 ** transport_try)))
                attempt.rate_limit_waits.append(wait)
                if wait > config.GROQ_RATE_LIMIT_RESUME_S:
                    raise GroqCheckpointExit(wait)
                time.sleep(wait)
                continue
            self._fail_fast(status)
            if self._is_retryable_status(status):
                if transport_try == self.max_transport_attempts:
                    attempt.pending = True
                    attempt.transport_errors.append(f"HTTP {status} after {transport_try} attempts")
                    return attempt
                backoff = min(30.0, (2 ** (transport_try - 1)) + random.uniform(0, 1.0))
                time.sleep(backoff)
                continue
            snippet = response.text[:300] if response.text else ""
            raise GroqError(f"unexpected Groq response HTTP {status}: {snippet}")
        attempt.pending = True
        return attempt

    def complete(self, messages: list[dict[str, str]]) -> LogicalAttempt:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": config.GROQ_TEMPERATURE,
            "stream": False,
            "response_format": {
                "type": "json_schema",
                "json_schema": config.RESPONSE_JSON_SCHEMA,
            },
            "max_completion_tokens": config.GROQ_MAX_COMPLETION_TOKENS,
        }
        meta = {"model": self.model, "schema_name": config.GENERATION_SCHEMA_NAME}
        return self._post(payload, meta)


def _item_schema_errors(item: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    try:
        parsed = ViewItem(**item)
    except ValidationError as exc:
        for err in exc.errors():
            errors.append(f"{'.'.join(str(p) for p in err['loc']) or 'item'}: {err['msg']}")
        return errors
    if not parsed.text.strip():
        errors.append("empty proposition/question text")
    if not parsed.support_quote.strip():
        errors.append("empty support_quote")
    return errors


def validate_output(
    raw: Any, chunk: ChunkRecord, tokenizer
) -> tuple[dict[str, Any] | None, list[str], list[dict[str, Any]]]:
    errors: list[str] = []
    rejected: list[dict[str, Any]] = []
    if not isinstance(raw, dict):
        errors.append("response is not a JSON object")
        return None, errors, rejected
    try:
        views = RetrievalViews(**raw)
    except ValidationError as exc:
        for err in exc.errors():
            errors.append(f"{'.'.join(str(p) for p in err['loc']) or 'root'}: {err['msg']}")
        return None, errors, rejected

    def clean(items: list[ViewItem]) -> tuple[list[dict[str, Any]], list[str]]:
        kept: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in items:
            text = item.text
            quote = item.support_quote
            if quote not in chunk.source_text:
                errors.append(f"support_quote is not an exact substring of the excerpt: {quote[:80]!r}")
                continue
            if text in seen:
                continue
            seen.add(text)
            token_count = len(tokenizer(text, add_special_tokens=True).input_ids)
            if token_count > config.MAX_MODEL_INPUT_TOKENS:
                rejected.append({"text": text, "quote": quote, "reason": f"{token_count} tokens > {config.MAX_MODEL_INPUT_TOKENS}"})
                continue
            kept.append({"text": text, "support_quote": quote})
        return kept

    propositions_out = clean(views.propositions)
    questions_out = clean(views.questions)
    output = {
        "propositions": propositions_out,
        "questions": questions_out,
    }
    return output, errors, rejected


def generation_cache_key(chunk: ChunkRecord) -> str:
    options = generation_request_options(config.get_groq_model())
    options.pop("timeout_s", None)
    identity = {
        "source_sha256": chunk.source_sha256,
        "title": chunk.title,
        "chunk_config_hash": chunk.chunk_config_hash,
        "prompt_version": config.SYSTEM_PROMPT_VERSION,
        "prompt_sha256": system_prompt_sha256(),
        "schema_sha256": response_schema_sha256(),
        "provider": "groq",
        **options,
        "namespace": generation_cache_namespace(),
    }
    return sha256_hex(canonical_json(identity))


class GenerationCache:
    def __init__(self, namespace: str | None = None):
        self.namespace = namespace or generation_cache_namespace()
        self.root = config.GENERATION_DIR / self.namespace
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def load(self, key: str) -> dict[str, Any] | None:
        path = self.path_for(key)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text("utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def save(self, key: str, payload: dict[str, Any]) -> None:
        path = self.path_for(key)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        tmp.replace(path)

    def iter_all(self) -> list[tuple[str, dict[str, Any]]]:
        results: list[tuple[str, dict[str, Any]]] = []
        for path in self.root.glob("*.json"):
            try:
                payload = json.loads(path.read_text("utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            results.append((path.stem, payload))
        return results


def is_completed(payload: dict[str, Any] | None) -> bool:
    if payload is None:
        return False
    return payload.get("status") in ("valid", "valid_empty", "invalid")


def completed_status(payload: dict[str, Any] | None) -> str | None:
    if is_completed(payload):
        return payload.get("status")
    return None


def generate_for_chunk(
    client: GroqClient,
    chunk: ChunkRecord,
    tokenizer,
    cache_key: str,
) -> dict[str, Any]:
    user_content = f"Title: {chunk.title}\n\nExcerpt:\n{chunk.source_text}"
    messages: list[dict[str, str]] = [
        {"role": "system", "content": config.SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    attempts: list[dict[str, Any]] = []
    status = "pending"
    final_output: dict[str, Any] | None = None
    rejected_all: list[dict[str, Any]] = []

    for logical_index in range(1 + config.GROQ_CONTENT_REPAIR_ATTEMPTS):
        attempt = client.complete(messages)
        payload_attempt = attempt.to_dict()
        attempts.append(payload_attempt)
        if attempt.pending or attempt.output_data is None or attempt.output_data.get("raw") is None:
            status = "pending"
            break
        raw_content = attempt.output_data["raw"]
        try:
            raw_json: Any = json.loads(raw_content)
        except json.JSONDecodeError as exc:
            payload_attempt["validation_errors"].append(f"malformed JSON: {exc}")
            attempts[-1] = payload_attempt
            if logical_index < config.GROQ_CONTENT_REPAIR_ATTEMPTS:
                if raw_content.strip():
                    messages.append({"role": "assistant", "content": raw_content})
                messages.append({"role": "user", "content": config.REPAIR_INSTRUCTION_TEMPLATE.format(errors="; ".join(payload_attempt["validation_errors"]))})
                continue
            status = "invalid"
            break
        output, errors, rejected = validate_output(raw_json, chunk, tokenizer)
        payload_attempt["validation_errors"].extend(errors)
        attempts[-1] = payload_attempt
        rejected_all.extend(rejected)
        if output is not None and not errors:
            final_output = output
            n_items = len(output["propositions"]) + len(output["questions"])
            status = "valid" if n_items > 0 else "valid_empty"
            break
        if logical_index < config.GROQ_CONTENT_REPAIR_ATTEMPTS:
            if raw_content.strip():
                messages.append({"role": "assistant", "content": raw_content})
            messages.append({"role": "user", "content": config.REPAIR_INSTRUCTION_TEMPLATE.format(errors="; ".join(errors or payload_attempt["validation_errors"]))})
            continue
        status = "invalid"
        break

    return {
        "cache_key": cache_key,
        "namespace": generation_cache_namespace(),
        "chunk_id": chunk.chunk_id,
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "source_sha256": chunk.source_sha256,
        "chunk_config_hash": chunk.chunk_config_hash,
        "prompt_version": config.SYSTEM_PROMPT_VERSION,
        "prompt_sha256": system_prompt_sha256(),
        "schema_sha256": response_schema_sha256(),
        "model": config.get_groq_model(),
        "request_options": generation_request_options(config.get_groq_model()),
        "status": status,
        "output": final_output,
        "rejected_items": rejected_all,
        "attempts": attempts,
        "modified_utc": datetime.now(timezone.utc).isoformat(),
    }


def pilot_chunk_order(chunks: Sequence[ChunkRecord]) -> list[ChunkRecord]:
    return sorted(chunks, key=lambda c: sha256_hex(c.chunk_id))


def review_chunk_order(chunks: Sequence[ChunkRecord]) -> list[ChunkRecord]:
    return sorted(chunks, key=lambda c: sha256_hex(c.chunk_id + ":review"))


def aggregate_usage(cache: GenerationCache | None = None) -> dict[str, Any]:
    cache = cache or GenerationCache()
    payloads = [p for _, p in cache.iter_all()]
    completed = [p for p in payloads if is_completed(p)]
    pending = [p for p in payloads if not is_completed(p)]
    tokens_input = 0
    tokens_output = 0
    tokens_reasoning = 0
    unknown_usage_requests = 0
    latency: list[float] = []
    rate_limit_waits: list[float] = []
    transport_attempts = 0
    logical_attempts = 0
    requests = 0
    for payload in payloads:
        for attempt in payload.get("attempts", []):
            requests += 1
            logical_attempts += 1
            transport_attempts += attempt.get("transport_attempts", 0)
            if attempt.get("latency_s") is not None:
                latency.append(attempt["latency_s"])
            rate_limit_waits.extend(attempt.get("rate_limit_waits", []))
            usage = attempt.get("usage")
            if usage:
                inp = usage.get("prompt_tokens") if "prompt_tokens" in usage else usage.get("input_tokens")
                out = usage.get("completion_tokens") if "completion_tokens" in usage else usage.get("output_tokens")
                reasoning = usage.get("reasoning_tokens") if "reasoning_tokens" in usage else None
                if inp is None or out is None:
                    unknown_usage_requests += 1
                else:
                    tokens_input += int(inp)
                    tokens_output += int(out)
                    if reasoning is not None:
                        tokens_reasoning += int(reasoning)
            else:
                unknown_usage_requests += 1
    status_counts = {"valid": 0, "valid_empty": 0, "invalid": 0, "pending": len(pending)}
    for payload in completed:
        status_counts[payload.get("status", "")] += 1
    return {
        "namespace": cache.namespace,
        "requests": requests,
        "logical_attempts": logical_attempts,
        "transport_attempts_total": transport_attempts,
        "chunks_completed": len(completed),
        "chunks_pending_in_cache": len(pending),
        "status_counts": status_counts,
        "tokens_input": tokens_input,
        "tokens_output": tokens_output,
        "tokens_reasoning": tokens_reasoning,
        "unknown_usage_requests": unknown_usage_requests,
        "latency_seconds": latency,
        "rate_limit_waits": rate_limit_waits,
        "updated_utc": datetime.now(timezone.utc).isoformat(),
    }


def usage_summary(usage: dict[str, Any], remaining_chunks: int = 0) -> dict[str, Any]:
    latency = usage.get("latency_seconds", [])
    waits = usage.get("rate_limit_waits", [])
    latency_median = float(np.median(latency)) if latency else None
    latency_p95 = float(np.percentile(latency, 95)) if latency else None
    mean_latency = float(np.mean(latency)) if latency else None
    mean_wait = float(np.mean(waits)) if waits else 0.0
    completed = usage.get("chunks_completed", 0)
    est_input = est_output = est_seconds = None
    if completed > 0:
        per_chunk_in = usage.get("tokens_input", 0) / completed
        per_chunk_out = usage.get("tokens_output", 0) / completed
        est_input = per_chunk_in * remaining_chunks
        est_output = per_chunk_out * remaining_chunks
        per_chunk_time = (mean_latency or 0.0) + (mean_wait or 0.0)
        est_seconds = per_chunk_time * remaining_chunks if mean_latency is not None else None
    return {
        "latency_median_s": latency_median,
        "latency_p95_s": latency_p95,
        "mean_rate_limit_wait_s": float(mean_wait) if waits else None,
        "estimate_remaining_chunks": remaining_chunks,
        "estimate_tokens_input": est_input,
        "estimate_tokens_output": est_output,
        "estimate_seconds": est_seconds,
        "cost": "unknown (no input/output prices configured)",
    }


def write_review_csv(chunks: Sequence[ChunkRecord], cache: GenerationCache, output_path: Path) -> list[str]:
    ordered = review_chunk_order(chunks)
    by_key = {p["cache_key"]: p for _, p in cache.iter_all() if is_completed(p)}
    rows: list[dict[str, Any]] = []
    for chunk in ordered:
        payload = by_key.get(generation_cache_key(chunk))
        if payload is None:
            continue
        rows.append(
            {
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "title": chunk.title,
                "status": payload.get("status"),
                "n_propositions": len((payload.get("output") or {}).get("propositions", []) or []),
                "n_questions": len((payload.get("output") or {}).get("questions", []) or []),
                "propositions_json": json.dumps((payload.get("output") or {}).get("propositions", []), ensure_ascii=False),
                "questions_json": json.dumps((payload.get("output") or {}).get("questions", []), ensure_ascii=False),
                "source_text": chunk.source_text,
                "unsupported_statements": "",
                "missing_qualifiers": "",
                "invalid_question_premises": "",
                "semantic_notes": "",
                "review_status": "pending",
            }
        )
    tmp = output_path.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
        else:
            fh.write("chunk_id,doc_id,title,status,n_propositions,n_questions,propositions_json,questions_json,source_text,unsupported_statements,missing_qualifiers,invalid_question_premises,semantic_notes,review_status\n")
    tmp.replace(output_path)
    return [str(row["chunk_id"]) for row in rows]