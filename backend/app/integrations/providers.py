"""Typed provider registry and bounded connection checks.

Connection checks make one small, read-only request. Adapters never return provider
payloads and never log request headers, query strings, or exception text.
"""

from __future__ import annotations

import asyncio
import base64
import time
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

import httpx
from pydantic import BaseModel, ConfigDict

from app.core.config import Settings


class ProviderId(StrEnum):
    OPENAI = "openai"
    OPENREGISTER = "openregister"
    COMPANIES_HOUSE = "companies_house"
    TAVILY = "tavily"
    LANGSMITH = "langsmith"
    N8N = "n8n"
    GNEWS = "gnews"
    SUPABASE = "supabase"


class ConnectionState(StrEnum):
    NOT_CONFIGURED = "not_configured"
    UNTESTED = "untested"
    CONNECTED = "connected"
    FAILED = "failed"
    RATE_LIMITED = "rate_limited"


class ProviderTestResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    provider: ProviderId
    succeeded: bool
    latency_ms: int
    error_code: str | None = None
    retry_after_seconds: int | None = None
    usage_unit: str
    usage_quantity: Decimal
    estimated_cost: Decimal | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class ProviderDefinition:
    id: ProviderId
    name: str
    description: str
    category: str
    icon: str
    setup_instructions: tuple[str, ...]
    connection_test: str
    may_consume_quota: bool
    secret_env_name: str | None


class ProviderAdapter(Protocol):
    provider: ProviderId

    async def test_connection(self, settings: Settings) -> ProviderTestResult: ...


@dataclass(frozen=True)
class RequestSpec:
    method: str
    url: str
    headers: dict[str, str]
    params: dict[str, str] | None = None
    json_body: dict[str, object] | None = None
    retry_limit: int = 0
    usage_unit: str = "requests"
    usage_quantity: Decimal = Decimal("1")
    estimated_cost: Decimal | None = None


def _retry_after(response: httpx.Response) -> int | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return min(max(int(value), 1), 300)
    except ValueError:
        return None


def _classify(status_code: int) -> tuple[bool, str | None, ConnectionState]:
    if 200 <= status_code < 300:
        return True, None, ConnectionState.CONNECTED
    if status_code in {401, 403}:
        return False, "authentication_failed", ConnectionState.FAILED
    if status_code == 429:
        return False, "rate_limited", ConnectionState.RATE_LIMITED
    if status_code >= 500:
        return False, "provider_unavailable", ConnectionState.FAILED
    if status_code == 404:
        return False, "endpoint_not_found", ConnectionState.FAILED
    return False, "request_rejected", ConnectionState.FAILED


async def _request_result(
    provider: ProviderId, spec: RequestSpec, *, timeout_seconds: float = 5.0
) -> ProviderTestResult:
    started = time.perf_counter()
    attempts = 1 + min(max(spec.retry_limit, 0), 1)
    retry_after: int | None = None
    succeeded = False
    error_code: str | None = None
    state = ConnectionState.FAILED
    usage_quantity = spec.usage_quantity
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds),
            follow_redirects=False,
            max_redirects=0,
        ) as client:
            for attempt in range(attempts):
                try:
                    response = await client.request(
                        spec.method,
                        spec.url,
                        headers=spec.headers,
                        params=spec.params,
                        json=spec.json_body,
                    )
                except httpx.TimeoutException:
                    error_code = "timeout"
                    break
                except httpx.TransportError:
                    error_code = "network_error"
                    if attempt + 1 < attempts:
                        await asyncio.sleep(0.15)
                        continue
                    break

                succeeded, error_code, state = _classify(response.status_code)
                if succeeded and provider == ProviderId.TAVILY:
                    try:
                        reported_credits = response.json().get("usage", {}).get("credits")
                        if isinstance(reported_credits, int | float):
                            usage_quantity = Decimal(str(reported_credits))
                    except (AttributeError, TypeError, ValueError):
                        pass
                retry_after = (
                    _retry_after(response) if state == ConnectionState.RATE_LIMITED else None
                )
                if response.status_code in {502, 503} and attempt + 1 < attempts:
                    await asyncio.sleep(0.15)
                    continue
                break
    except (httpx.InvalidURL, ValueError):
        error_code = "invalid_provider_configuration"

    return ProviderTestResult(
        provider=provider,
        succeeded=succeeded,
        latency_ms=max(0, round((time.perf_counter() - started) * 1000)),
        error_code=error_code,
        retry_after_seconds=retry_after,
        usage_unit=spec.usage_unit,
        usage_quantity=usage_quantity,
        estimated_cost=spec.estimated_cost,
    )


class HttpProviderAdapter:
    provider: ProviderId

    def build_request(self, settings: Settings) -> RequestSpec:
        raise NotImplementedError

    async def test_connection(self, settings: Settings) -> ProviderTestResult:
        return await _request_result(self.provider, self.build_request(settings))


class OpenAIAdapter(HttpProviderAdapter):
    provider = ProviderId.OPENAI

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.openai_api_key is not None
        return RequestSpec(
            "GET",
            "https://api.openai.com/v1/models",
            {"Authorization": f"Bearer {settings.openai_api_key.get_secret_value()}"},
            retry_limit=1,
        )


class OpenRegisterAdapter(HttpProviderAdapter):
    provider = ProviderId.OPENREGISTER

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.openregister_api_key is not None
        return RequestSpec(
            "GET",
            f"{str(settings.openregister_base_url).rstrip('/')}/v1/autocomplete/company",
            {"Authorization": f"Bearer {settings.openregister_api_key.get_secret_value()}"},
            params={"query": "CompanyScope integration test"},
            usage_unit="credits",
            estimated_cost=None,
        )


class CompaniesHouseAdapter(HttpProviderAdapter):
    provider = ProviderId.COMPANIES_HOUSE

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.companies_house_api_key is not None
        value = f"{settings.companies_house_api_key.get_secret_value()}:".encode()
        auth = base64.b64encode(value).decode("ascii")
        return RequestSpec(
            "GET",
            "https://api.company-information.service.gov.uk/company/00000006",
            {"Authorization": f"Basic {auth}"},
        )


class TavilyAdapter(HttpProviderAdapter):
    provider = ProviderId.TAVILY

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.tavily_api_key is not None
        return RequestSpec(
            "POST",
            "https://api.tavily.com/search",
            {
                "Authorization": f"Bearer {settings.tavily_api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
            json_body={
                "query": "CompanyScope integration connectivity check",
                "search_depth": "basic",
                "max_results": 1,
                "include_answer": False,
                "include_usage": True,
            },
            usage_unit="credits",
            estimated_cost=None,
        )


class LangSmithAdapter(HttpProviderAdapter):
    provider = ProviderId.LANGSMITH

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.langsmith_api_key is not None
        return RequestSpec(
            "GET",
            f"{str(settings.langsmith_endpoint).rstrip('/')}/api/v1/info/health",
            {"X-Api-Key": settings.langsmith_api_key.get_secret_value()},
            retry_limit=1,
        )


class N8nAdapter(HttpProviderAdapter):
    provider = ProviderId.N8N

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.n8n_api_key is not None and settings.n8n_base_url is not None
        return RequestSpec(
            "GET",
            f"{str(settings.n8n_base_url).rstrip('/')}/api/v1/workflows",
            {"X-N8N-API-KEY": settings.n8n_api_key.get_secret_value()},
            params={"limit": "1"},
            retry_limit=1,
        )


class GNewsAdapter(HttpProviderAdapter):
    provider = ProviderId.GNEWS

    def build_request(self, settings: Settings) -> RequestSpec:
        assert settings.gnews_api_key is not None
        return RequestSpec(
            "GET",
            "https://gnews.io/api/v4/search",
            params={
                "q": '"CompanyScope connectivity check"',
                "lang": "en",
                "max": "1",
                "apikey": settings.gnews_api_key.get_secret_value(),
            },
            usage_unit="requests",
            estimated_cost=None,
        )


PROVIDER_DEFINITIONS: tuple[ProviderDefinition, ...] = (
    ProviderDefinition(
        ProviderId.OPENAI,
        "OpenAI",
        "AI synthesis and evidence verification.",
        "AI & reasoning",
        "sparkles",
        (
            "Add COMPANYSCOPE_OPENAI_API_KEY to backend/.env.",
            "The test lists available models; it does not generate tokens.",
        ),
        "One authenticated models-list request; no model inference.",
        True,
        "COMPANYSCOPE_OPENAI_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.OPENREGISTER,
        "OpenRegister",
        "German corporate register intelligence.",
        "Corporate data",
        "building",
        (
            "Create a server-side API key at OpenRegister.",
            "Set COMPANYSCOPE_OPENREGISTER_API_KEY in backend/.env.",
        ),
        "One autocomplete call; consumes one credit.",
        True,
        "COMPANYSCOPE_OPENREGISTER_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.COMPANIES_HOUSE,
        "Companies House",
        "Official UK company register data.",
        "Corporate data",
        "landmark",
        (
            "Create an API key in the Companies House developer account.",
            "Set COMPANYSCOPE_COMPANIES_HOUSE_API_KEY in backend/.env.",
        ),
        "One read-only request for a fixed public company record.",
        True,
        "COMPANYSCOPE_COMPANIES_HOUSE_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.TAVILY,
        "Tavily",
        "Web search for source discovery.",
        "Research sources",
        "search",
        ("Create a Tavily API key.", "Set COMPANYSCOPE_TAVILY_API_KEY in backend/.env."),
        "One basic search; may consume one credit.",
        True,
        "COMPANYSCOPE_TAVILY_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.LANGSMITH,
        "LangSmith",
        "Tracing and evaluation observability.",
        "Observability",
        "activity",
        (
            "Create a LangSmith API key.",
            "Set COMPANYSCOPE_LANGSMITH_API_KEY and the endpoint in backend/.env.",
        ),
        "One health request; no trace is created.",
        True,
        "COMPANYSCOPE_LANGSMITH_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.N8N,
        "n8n",
        "Workflow automation and scheduled operations.",
        "Automation",
        "workflow",
        (
            "Create an n8n API key.",
            "Set COMPANYSCOPE_N8N_BASE_URL and COMPANYSCOPE_N8N_API_KEY in backend/.env.",
        ),
        "One read-only request for up to one workflow; payload is discarded.",
        True,
        "COMPANYSCOPE_N8N_API_KEY",
    ),
    ProviderDefinition(
        ProviderId.GNEWS,
        "GNews",
        "Optional news discovery for corporate events.",
        "Research sources",
        "newspaper",
        ("Create a GNews API key.", "Set COMPANYSCOPE_GNEWS_API_KEY in backend/.env."),
        "One minimal search; provider quota or charges may apply.",
        True,
        "COMPANYSCOPE_GNEWS_API_KEY",
    ),
)

ADAPTERS: dict[ProviderId, ProviderAdapter] = {
    ProviderId.OPENAI: OpenAIAdapter(),
    ProviderId.OPENREGISTER: OpenRegisterAdapter(),
    ProviderId.COMPANIES_HOUSE: CompaniesHouseAdapter(),
    ProviderId.TAVILY: TavilyAdapter(),
    ProviderId.LANGSMITH: LangSmithAdapter(),
    ProviderId.N8N: N8nAdapter(),
    ProviderId.GNEWS: GNewsAdapter(),
}


def provider_is_configured(provider: ProviderId, settings: Settings) -> bool:
    def usable(secret) -> bool:
        if secret is None:
            return False
        value = secret.get_secret_value().strip()
        return bool(value) and value.lower() not in {"replace-me", "changeme", "your-api-key"}

    if provider == ProviderId.OPENAI:
        return usable(settings.openai_api_key)
    if provider == ProviderId.OPENREGISTER:
        return usable(settings.openregister_api_key)
    if provider == ProviderId.COMPANIES_HOUSE:
        return usable(settings.companies_house_api_key)
    if provider == ProviderId.TAVILY:
        return usable(settings.tavily_api_key)
    if provider == ProviderId.LANGSMITH:
        return usable(settings.langsmith_api_key)
    if provider == ProviderId.N8N:
        return usable(settings.n8n_api_key) and settings.n8n_base_url is not None
    if provider == ProviderId.GNEWS:
        return usable(settings.gnews_api_key)
    return False
