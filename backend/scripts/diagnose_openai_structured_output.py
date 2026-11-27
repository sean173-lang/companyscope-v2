#!/usr/bin/env python3
"""Explicitly gated, one-call check of the configured model and app JSON schema.

By default this is a local configuration/schema check and sends no network request.
Pass --run and type the confirmation phrase to make one minimal OpenAI request.
"""

from __future__ import annotations

import argparse
import asyncio

from openai import APIError, AsyncOpenAI
from pydantic import ValidationError

from app.core.config import get_settings
from app.services.corporate_research import ModelAnalysis, _analysis_schema

CONFIRMATION = "RUN MINIMAL OPENAI DIAGNOSTIC"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run",
        action="store_true",
        help="send one minimal request (incurs a small API charge)",
    )
    args = parser.parse_args()
    settings = get_settings()
    print(f"Configured research model: {settings.openai_research_model}")
    print("Application structured schema: present (strict JSON Schema)")
    if not args.run:
        print("No provider request sent. Add --run to request the gated diagnostic.")
        return 0
    if settings.openai_api_key is None:
        print("Diagnostic not run: OpenAI credential is not configured.")
        return 2
    try:
        confirmation = input(f'Type "{CONFIRMATION}" to continue: ')
    except (EOFError, KeyboardInterrupt):
        print("Diagnostic cancelled.")
        return 2
    if confirmation != CONFIRMATION:
        print("Diagnostic cancelled.")
        return 2
    return asyncio.run(
        _run(settings.openai_research_model, settings.openai_api_key.get_secret_value())
    )


async def _run(model: str, api_key: str) -> int:
    client = AsyncOpenAI(api_key=api_key, timeout=15.0, max_retries=0)
    try:
        response = await client.responses.create(
            model=model,
            instructions=(
                "Return only the requested JSON. This diagnostic contains no real company data."
            ),
            input=(
                'Return summary "Diagnostic only; no research performed." '
                "and an empty findings array."
            ),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "companyscope_research",
                    "strict": True,
                    "schema": _analysis_schema(),
                }
            },
            max_output_tokens=120,
            store=False,
        )
        try:
            ModelAnalysis.model_validate_json(response.output_text)
        except (ValidationError, ValueError, AttributeError):
            print("OpenAI diagnostic | response received | structured_output=invalid")
            return 1
        usage = response.usage
        input_tokens = getattr(usage, "input_tokens", None) if usage else None
        output_tokens = getattr(usage, "output_tokens", None) if usage else None
        print(
            "OpenAI diagnostic | HTTP 2xx | authentication accepted | "
            "structured_output=valid | "
            f"input_tokens={input_tokens if isinstance(input_tokens, int) else 'unavailable'} | "
            f"output_tokens={output_tokens if isinstance(output_tokens, int) else 'unavailable'}"
        )
        return 0
    except APIError as exc:
        status = getattr(exc, "status_code", None)
        if status in {401, 403}:
            result = "authentication rejected"
        elif status is not None:
            result = "request rejected"
        else:
            result = "provider unavailable or client error"
        http_status = status if status is not None else "unavailable"
        print(f"OpenAI diagnostic | HTTP {http_status} | {result}")
        return 1
    except Exception:
        # Do not expose exception messages, request headers, or provider payloads.
        print("OpenAI diagnostic | HTTP unavailable | provider unavailable or client error")
        return 1
    finally:
        await client.close()


if __name__ == "__main__":
    raise SystemExit(main())
