#!/usr/bin/env python3
"""Perform one minimal authentication probe each against Companies House and Tavily."""

from __future__ import annotations

import asyncio

import httpx

from app.core.config import get_settings
from app.integrations.providers import ADAPTERS, ProviderId, provider_is_configured

PROVIDERS = (
    ProviderId.COMPANIES_HOUSE,
    ProviderId.TAVILY,
)


def authentication_result(status_code: int | None) -> str:
    if status_code is None:
        return "indeterminate"
    if 200 <= status_code < 300:
        return "accepted"
    if status_code in {401, 403}:
        return "rejected"
    return "indeterminate"


async def check_provider(provider: ProviderId, settings) -> tuple[str, str]:
    if not provider_is_configured(provider, settings):
        return "not tested", "not tested"

    spec = ADAPTERS[provider].build_request(settings)
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(8.0, connect=4.0),
            follow_redirects=False,
            max_redirects=0,
        ) as client:
            async with client.stream(
                spec.method,
                spec.url,
                headers=spec.headers,
                params=spec.params,
                json=spec.json_body,
            ) as response:
                status = str(response.status_code)
                return status, authentication_result(response.status_code)
    except httpx.TimeoutException:
        return "timeout", "indeterminate"
    except httpx.HTTPError:
        return "unavailable", "indeterminate"


async def run_diagnostics() -> list[tuple[str, str, str]]:
    settings = get_settings()
    results = []
    for provider in PROVIDERS:
        status, auth = await check_provider(provider, settings)
        label = "Companies House" if provider == ProviderId.COMPANIES_HOUSE else "Tavily"
        results.append((label, status, auth))
    return results


def main() -> int:
    for provider, status, auth in asyncio.run(run_diagnostics()):
        print(f"{provider} | HTTP {status} | authentication {auth}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
