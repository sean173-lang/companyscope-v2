import asyncio
import time
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt import PyJWK
from pydantic import SecretStr

from app.api.dependencies import get_authenticated_session
from app.auth import InvalidAccessToken, verify_supabase_access_token
from app.core.config import Settings
from app.integrations.providers import (
    OpenRegisterAdapter,
    ProviderId,
    RequestSpec,
    TavilyAdapter,
    _request_result,
)
from app.main import app

client = TestClient(app)
JWT_SECRET = "synthetic-test-only-jwt-secret-never-reuse"
SUPABASE_URL = "https://synthetic-project.supabase.co"


def _settings(**overrides) -> Settings:
    values = {
        "supabase_url": SUPABASE_URL,
        "supabase_jwt_secret": SecretStr(JWT_SECRET),
        "_env_file": None,
        **overrides,
    }
    return Settings(**values)


def _token(**overrides) -> str:
    now = int(time.time())
    claims = {
        "iss": f"{SUPABASE_URL}/auth/v1",
        "aud": "authenticated",
        "sub": str(uuid4()),
        "role": "authenticated",
        "iat": now,
        "exp": now + 300,
        **overrides,
    }
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def test_supabase_jwt_requires_signature_issuer_audience_role_and_uuid_subject() -> None:
    user_id = verify_supabase_access_token(_token(), _settings())
    assert user_id

    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(role="service_role"), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(sub="not-a-uuid"), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(aud="anon"), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(iss="https://attacker.example/auth/v1"), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(type="refresh"), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(_token(is_anonymous=True), _settings())
    with pytest.raises(InvalidAccessToken):
        verify_supabase_access_token(
            _token(),
            _settings(supabase_jwt_secret=SecretStr("wrong-secret-also-over-thirty-two-chars")),
        )


def test_supabase_jwt_rejects_missing_secret_for_legacy_hs256() -> None:
    settings = Settings(supabase_url=SUPABASE_URL, _env_file=None)
    with pytest.raises(RuntimeError, match="not configured securely"):
        verify_supabase_access_token(_token(), settings)
    with pytest.raises(RuntimeError, match="not configured securely"):
        verify_supabase_access_token(
            _token(), _settings(supabase_jwt_secret=SecretStr("too-short"))
        )


def test_supabase_jwt_verifies_asymmetric_jwks_signatures(monkeypatch) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    user_id = uuid4()
    now = int(time.time())
    token = jwt.encode(
        {
            "iss": f"{SUPABASE_URL}/auth/v1",
            "aud": "authenticated",
            "sub": str(user_id),
            "role": "authenticated",
            "iat": now,
            "exp": now + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "synthetic-signing-key"},
    )
    signing_key = PyJWK.from_dict(
        {
            "kty": "RSA",
            "kid": "synthetic-signing-key",
            "use": "sig",
            "alg": "RS256",
            **jwt.algorithms.RSAAlgorithm.to_jwk(public_key, as_dict=True),
        }
    )

    class FakeJwksClient:
        def get_signing_key_from_jwt(self, _token):
            return signing_key

    monkeypatch.setattr("app.auth._jwks_client", lambda _url: FakeJwksClient())
    assert verify_supabase_access_token(token, _settings(supabase_jwt_secret=None)) == user_id


def test_protected_integration_routes_require_authentication() -> None:
    assert client.get("/api/v1/integrations/workspaces").status_code == 401
    assert client.get("/api/v1/integrations").status_code == 401
    response = client.post(
        "/api/v1/integrations/openai/test",
        json={"confirm_external_request": True},
    )
    assert response.status_code == 401


def test_authenticated_session_sets_only_verified_user_transaction_locally() -> None:
    user_id = uuid4()

    class FakeSession:
        statements = []

        def execute(self, statement, parameters):
            self.statements.append((str(statement), parameters))

    session = FakeSession()
    dependency = get_authenticated_session(user_id=user_id, session=session)
    next(dependency)

    statement, parameters = session.statements[0]
    assert "set_config('companyscope.user_id'" in statement
    assert parameters == {"user_id": str(user_id)}


def test_settings_do_not_represent_provider_secrets() -> None:
    secret = "provider-test-key-do-not-show"
    settings = _settings(openai_api_key=SecretStr(secret), tavily_api_key=SecretStr(secret))

    assert secret not in repr(settings)
    assert secret not in str(settings.model_dump())


def test_openregister_test_records_credit_without_fabricating_euro_cost() -> None:
    adapter = OpenRegisterAdapter()
    settings = _settings(openregister_api_key=SecretStr("synthetic-openregister-key"))
    request = adapter.build_request(settings)

    assert request.method == "GET"
    assert request.params == {"query": "CompanyScope integration test"}
    assert request.usage_unit == "credits"
    assert request.usage_quantity == 1
    assert request.estimated_cost is None


def test_tavily_credential_is_sent_only_as_server_side_bearer_header() -> None:
    adapter = TavilyAdapter()
    key = "synthetic-tavily-key"
    request = adapter.build_request(_settings(tavily_api_key=SecretStr(key)))

    assert request.headers["Authorization"] == f"Bearer {key}"
    assert request.json_body is not None
    assert key not in str(request.json_body)
    assert request.json_body["include_usage"] is True


def test_tavily_uses_reported_credit_quantity(monkeypatch) -> None:
    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def request(self, *_args, **_kwargs):
            return httpx.Response(200, json={"usage": {"credits": 2}})

    monkeypatch.setattr("app.integrations.providers.httpx.AsyncClient", FakeClient)
    result = asyncio.run(
        _request_result(
            ProviderId.TAVILY,
            RequestSpec(
                "POST",
                "https://provider.example/search",
                {},
                usage_unit="credits",
                estimated_cost=None,
            ),
        )
    )
    assert result.succeeded is True
    assert result.usage_quantity == 2
    assert result.estimated_cost is None


def test_provider_rate_limit_is_classified_without_provider_body(monkeypatch) -> None:
    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def request(self, *_args, **_kwargs):
            return httpx.Response(
                429,
                headers={"Retry-After": "9"},
                text="provider secret response that must not be returned",
            )

    monkeypatch.setattr("app.integrations.providers.httpx.AsyncClient", FakeClient)
    result = asyncio.run(
        _request_result(
            ProviderId.OPENREGISTER,
            RequestSpec("GET", "https://provider.example/test", {}, usage_unit="credits"),
        )
    )

    assert result.succeeded is False
    assert result.error_code == "rate_limited"
    assert result.retry_after_seconds == 9
    assert result.usage_quantity == 1
    assert "provider secret response" not in str(result.model_dump())


def test_transient_retries_are_bounded_to_one_retry(monkeypatch) -> None:
    class FakeClient:
        def __init__(self):
            self.calls = 0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def request(self, *_args, **_kwargs):
            self.calls += 1
            return httpx.Response(503 if self.calls == 1 else 200)

    fake_client = FakeClient()
    monkeypatch.setattr(
        "app.integrations.providers.httpx.AsyncClient", lambda **_kwargs: fake_client
    )
    result = asyncio.run(
        _request_result(
            ProviderId.OPENAI,
            RequestSpec("GET", "https://provider.example/test", {}, retry_limit=20),
        )
    )

    assert result.succeeded is True
    assert fake_client.calls == 2
