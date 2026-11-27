"""Verify Supabase user access tokens before any protected API operation."""

from __future__ import annotations

from functools import lru_cache
from typing import Any
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWTError

from app.core.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False, description="Supabase user access token")


class InvalidAccessToken(Exception):
    """Raised for an invalid, expired, or incorrectly scoped Supabase token."""


class AuthKeyUnavailable(Exception):
    """Raised when the Supabase public signing keys cannot be reached."""


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url, timeout=4, cache_keys=True, max_cached_keys=16)


def verify_supabase_access_token(token: str, settings: Settings) -> UUID:
    """Verify signature, issuer, audience, expiry, role, and subject; return the UUID."""
    if not token or len(token) > 8192:
        raise InvalidAccessToken
    if settings.supabase_url is None:
        raise RuntimeError("Supabase JWT verification is not configured")

    issuer = f"{str(settings.supabase_url).rstrip('/')}/auth/v1"
    try:
        header = jwt.get_unverified_header(token)
        algorithm = header.get("alg")
        if algorithm == "HS256":
            secret = (
                settings.supabase_jwt_secret.get_secret_value()
                if settings.supabase_jwt_secret is not None
                else ""
            )
            if len(secret) < 32:
                raise RuntimeError("Legacy Supabase JWT secret is not configured securely")
            key: Any = secret
            algorithms = ["HS256"]
        elif algorithm in {"ES256", "RS256"}:
            jwks_url = f"{str(settings.supabase_url).rstrip('/')}/auth/v1/.well-known/jwks.json"
            key = _jwks_client(jwks_url).get_signing_key_from_jwt(token).key
            algorithms = [algorithm]
        else:
            raise InvalidAccessToken

        claims = jwt.decode(
            token,
            key,
            algorithms=algorithms,
            audience="authenticated",
            issuer=issuer,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
        if claims.get("role") != "authenticated":
            raise InvalidAccessToken
        if claims.get("type", "access") != "access" or claims.get("is_anonymous") is True:
            raise InvalidAccessToken
        return UUID(claims["sub"])
    except PyJWKClientConnectionError as exc:
        raise AuthKeyUnavailable from exc
    except (PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise InvalidAccessToken from exc


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> UUID:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid bearer access token is required.")
    try:
        return verify_supabase_access_token(credentials.credentials, settings)
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Authentication is not configured.") from None
    except AuthKeyUnavailable:
        raise HTTPException(
            status_code=503, detail="Authentication verification is unavailable."
        ) from None
    except InvalidAccessToken:
        raise HTTPException(
            status_code=401, detail="The access token is invalid or expired."
        ) from None
