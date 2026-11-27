#!/usr/bin/env python3
"""Run the explicitly confirmed Tesco PLC research flow through local n8n."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
from dotenv import dotenv_values

DEFAULT_WEBHOOK = "http://127.0.0.1:5678/webhook-test/companyscope/round1/research"
SUPABASE_ENV_PATH = Path(__file__).resolve().parents[2] / "frontend" / ".env"
BACKEND_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV_PATH = BACKEND_ROOT / ".env"
EVIDENCE_DIR = Path(__file__).resolve().parents[2] / "docs" / "evidence"
API_BASE_URL = "http://127.0.0.1:8011/api/v1"
WORKSPACE_ID = "de730c5b-453d-4eae-8727-2ab0a8bf0c35"
WORKSPACE_PREFLIGHT_URL = f"{API_BASE_URL}/integrations/workspaces"
GRANT_URL = f"{API_BASE_URL}/research/execution-grants"
RESEARCH_BODY = {
    "company_name": "Tesco PLC",
    "jurisdiction": "GB",
    "confirm_external_request": True,
}
EXPECTED_WEBHOOK_PATHS = {
    "/webhook-test/companyscope/round1/research",
    "/webhook/companyscope/round1/research",
}


def validate_webhook_url(value: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Webhook URL must be an absolute HTTP(S) URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Webhook URL cannot contain credentials, query, or fragment")
    if parsed.path not in EXPECTED_WEBHOOK_PATHS:
        raise ValueError("Webhook URL path is not an approved CompanyScope endpoint")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Remote webhook URLs must use HTTPS")
    return value


def load_supabase_config(env_path: Path = SUPABASE_ENV_PATH) -> tuple[str, str]:
    values = dotenv_values(env_path)
    url = values.get("VITE_SUPABASE_URL")
    # Supabase's new public key is named publishable; retain compatibility with
    # older frontend configurations that used the anon key variable name.
    key = values.get("VITE_SUPABASE_PUBLISHABLE_KEY") or values.get("VITE_SUPABASE_ANON_KEY")
    if not url or not key:
        raise ValueError("Supabase URL or public publishable key is missing from frontend/.env")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Supabase URL must be a credential-free HTTPS URL")
    if parsed.query or parsed.fragment:
        raise ValueError("Supabase URL must not contain a query or fragment")
    if not is_public_supabase_key(key):
        raise ValueError("Configured Supabase key is not a public publishable/anon key")
    return url.rstrip("/"), key


def is_public_supabase_key(key: str) -> bool:
    if key.startswith("sb_publishable_"):
        return True
    # Legacy anon keys are JWTs. Accept only a payload explicitly scoped to anon.
    try:
        import base64

        payload_part = key.split(".")[1]
        payload = json.loads(
            base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4))
        )
        return payload.get("role") == "anon"
    except (IndexError, ValueError, TypeError, json.JSONDecodeError):
        return False


def sign_in_for_access_token(
    client: httpx.Client, supabase_url: str, public_key: str, email: str, password: str
) -> str:
    try:
        response = client.post(
            f"{supabase_url}/auth/v1/token?grant_type=password",
            headers={"apikey": public_key, "Content-Type": "application/json"},
            json={"email": email, "password": password},
            timeout=20.0,
        )
    except httpx.HTTPError:
        raise RuntimeError(
            "Supabase sign-in request failed; verify network access and project status"
        ) from None
    if response.status_code != 200:
        raise RuntimeError(f"Supabase sign-in failed (HTTP {response.status_code})")
    try:
        token = response.json().get("access_token")
    except (ValueError, AttributeError):
        token = None
    if not isinstance(token, str) or not token:
        raise RuntimeError("Supabase sign-in response did not contain a user access token")
    return token


def verify_workspace(client: httpx.Client, access_token: str) -> bool:
    try:
        response = client.get(
            WORKSPACE_PREFLIGHT_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
    except httpx.HTTPError:
        raise RuntimeError(
            "Authenticated backend workspace check failed; verify the API is running"
        ) from None
    if response.status_code != 200:
        raise RuntimeError(
            f"Authenticated backend workspace check failed (HTTP {response.status_code})"
        )
    try:
        workspaces = response.json()
        return any(
            str(item.get("id")) == WORKSPACE_ID for item in workspaces if isinstance(item, dict)
        )
    except (ValueError, TypeError, AttributeError):
        raise RuntimeError("Authenticated backend returned an invalid workspace response") from None


def issue_execution_grant(client: httpx.Client, access_token: str) -> str:
    """Ask FastAPI to bind a short-lived capability to the authenticated workspace."""
    try:
        response = client.post(
            GRANT_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "X-Workspace-ID": WORKSPACE_ID,
                "Content-Type": "application/json",
            },
            json=RESEARCH_BODY,
            timeout=15.0,
        )
    except httpx.HTTPError:
        raise RuntimeError("Backend could not issue one-time research authorization") from None
    if response.status_code != 200:
        raise RuntimeError(
            f"Backend authorization failed (HTTP {response.status_code}); details suppressed"
        )
    try:
        value = response.json().get("execution_token")
    except (ValueError, AttributeError):
        value = None
    if not isinstance(value, str) or not 40 <= len(value) <= 128:
        raise RuntimeError("Backend returned an invalid one-time authorization")
    return value


def sanitize_response(value: Any, access_token: str) -> Any:
    sensitive_names = {
        "access_token",
        "refresh_token",
        "authorization",
        "password",
        "apikey",
        "api_key",
        "secret",
        "execution_token",
    }
    if isinstance(value, dict):
        return {
            key: "[REDACTED]"
            if key.lower() in sensitive_names
            else sanitize_response(item, access_token)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [sanitize_response(item, access_token) for item in value]
    if isinstance(value, str):
        return value.replace(access_token, "[REDACTED]") if access_token else value
    return value


RESEARCH_RESPONSE_IDS = ("company_id", "research_run_id", "snapshot_id", "report_id")


def extract_research_response(value: Any, *, depth: int = 0) -> dict[str, Any] | None:
    """Unwrap n8n's single-item/webhook envelopes without accepting non-results."""
    if depth > 4:
        return None
    if isinstance(value, list):
        return extract_research_response(value[0], depth=depth + 1) if len(value) == 1 else None
    if not isinstance(value, dict):
        return None
    if all(field in value for field in RESEARCH_RESPONSE_IDS):
        return value
    for key in ("body", "data", "response"):
        nested = value.get(key)
        if isinstance(nested, str):
            try:
                nested = json.loads(nested)
            except ValueError:
                continue
        if isinstance(nested, (dict, list)):
            result = extract_research_response(nested, depth=depth + 1)
            if result is not None:
                return result
    return None


def response_shape(value: Any) -> str:
    """Describe only safe response structure; never print token values or bodies."""
    if isinstance(value, dict):
        safe_keys = {
            "company_id",
            "research_run_id",
            "snapshot_id",
            "report_id",
            "execution_token",
            "body",
            "data",
            "response",
            "message",
            "error",
        }
        keys = sorted(str(key) for key in value if str(key).lower() in safe_keys)
        return f"object with {len(value)} fields; recognized fields={keys}"
    if isinstance(value, list):
        return f"array with {len(value)} items"
    return type(value).__name__


def safe_error_code(response: httpx.Response) -> str | None:
    """Extract only a bounded machine code from common FastAPI/n8n error envelopes."""
    try:
        payload = response.json()
    except ValueError:
        return None

    def find_code(value: Any, depth: int = 0) -> str | None:
        if depth > 5:
            return None
        if isinstance(value, dict):
            for key in ("code", "errorCode"):
                code = value.get(key)
                if (
                    isinstance(code, str)
                    and re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", code)
                    and code not in {"http_error", "internal_error"}
                ):
                    return code
            for key in ("error", "body", "data", "response", "cause", "message"):
                found = find_code(value.get(key), depth + 1)
                if found:
                    return found
        elif isinstance(value, list) and len(value) == 1:
            return find_code(value[0], depth + 1)
        elif isinstance(value, str):
            try:
                parsed = json.loads(value)
            except ValueError:
                parsed = None
            if isinstance(parsed, (dict, list)):
                found = find_code(parsed, depth + 1)
                if found:
                    return found
            match = re.search(r"\(([a-zA-Z0-9_.-]{1,80})\)", value)
            if match and match.group(1) not in {"http_error", "internal_error"}:
                return match.group(1)
        return None

    return find_code(payload)


def verify_persisted_result(payload: dict[str, Any], access_token: str) -> dict[str, Any]:
    """Read back this run under RLS using the restricted runtime database role."""
    backend_path = str(BACKEND_ROOT)
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)
    try:
        import jwt
        from sqlalchemy import create_engine, func, select, text
        from sqlalchemy.orm import Session

        from app.core.config import Settings
        from app.db.security import runtime_role_is_safe
        from app.db.session import psycopg_url
        from app.models import (
            ApiUsage,
            Company,
            CompanySnapshot,
            Finding,
            FindingSource,
            Report,
            ReportFinding,
            ResearchRun,
            Source,
        )

        claims = jwt.decode(
            access_token,
            options={"verify_signature": False, "verify_exp": False, "verify_aud": False},
        )
        user_id = str(claims["sub"])
        run_id = payload["research_run_id"]
        workspace_id = WORKSPACE_ID
        settings = Settings(_env_file=BACKEND_ENV_PATH)
        if not settings.database_url:
            raise RuntimeError("database is not configured")
        engine = create_engine(
            psycopg_url(
                settings.database_url,
                sslmode=settings.database_sslmode,
                sslrootcert=settings.database_sslrootcert,
            ),
            pool_pre_ping=True,
            connect_args={"connect_timeout": 3},
        )
        try:
            with Session(engine) as session, session.begin():
                if not runtime_role_is_safe(session.connection()):
                    raise RuntimeError("runtime role posture check failed")
                session.execute(
                    text("SELECT set_config('companyscope.user_id', :user_id, true)"),
                    {"user_id": user_id},
                )
                run = session.scalar(
                    select(ResearchRun).where(
                        ResearchRun.id == run_id,
                        ResearchRun.workspace_id == workspace_id,
                    )
                )
                if run is None:
                    raise RuntimeError("research run not visible in workspace")
                company_id = run.company_id
                counts = {
                    "company": int(
                        session.scalar(
                            select(func.count(Company.id)).where(
                                Company.id == company_id, Company.workspace_id == workspace_id
                            )
                        )
                        or 0
                    ),
                    "snapshot": int(
                        session.scalar(
                            select(func.count(CompanySnapshot.id)).where(
                                CompanySnapshot.id == payload["snapshot_id"],
                                CompanySnapshot.workspace_id == workspace_id,
                                CompanySnapshot.research_run_id == run.id,
                            )
                        )
                        or 0
                    ),
                    "source": int(
                        session.scalar(
                            select(func.count(Source.id)).where(
                                Source.workspace_id == workspace_id,
                                Source.research_run_id == run.id,
                            )
                        )
                        or 0
                    ),
                    "finding": int(
                        session.scalar(
                            select(func.count(Finding.id)).where(
                                Finding.workspace_id == workspace_id,
                                Finding.research_run_id == run.id,
                            )
                        )
                        or 0
                    ),
                    "finding_source": int(
                        session.scalar(
                            select(func.count(FindingSource.id)).where(
                                FindingSource.workspace_id == workspace_id,
                                FindingSource.finding_id.in_(
                                    select(Finding.id).where(
                                        Finding.workspace_id == workspace_id,
                                        Finding.research_run_id == run.id,
                                    )
                                ),
                            )
                        )
                        or 0
                    ),
                    "report": int(
                        session.scalar(
                            select(func.count(Report.id)).where(
                                Report.id == payload["report_id"],
                                Report.workspace_id == workspace_id,
                                Report.research_run_id == run.id,
                            )
                        )
                        or 0
                    ),
                    "report_finding": int(
                        session.scalar(
                            select(func.count(ReportFinding.id)).where(
                                ReportFinding.workspace_id == workspace_id,
                                ReportFinding.report_id == payload["report_id"],
                            )
                        )
                        or 0
                    ),
                    "api_usage": int(
                        session.scalar(
                            select(func.count(ApiUsage.id)).where(
                                ApiUsage.workspace_id == workspace_id,
                                ApiUsage.research_run_id == run.id,
                            )
                        )
                        or 0
                    ),
                }
                required_rows = ("company", "snapshot", "source", "report", "api_usage")
                if any(counts[key] < 1 for key in required_rows):
                    raise RuntimeError("one or more persisted record types are missing")
                usage = list(
                    session.scalars(
                        select(ApiUsage)
                        .where(
                            ApiUsage.workspace_id == workspace_id,
                            ApiUsage.research_run_id == run.id,
                        )
                        .order_by(ApiUsage.created_at, ApiUsage.id)
                    )
                )
                usage_evidence = [
                    {
                        "provider": row.provider,
                        "operation": row.operation,
                        "succeeded": row.succeeded,
                        "latency_ms": row.latency_ms,
                        "input_tokens": row.input_tokens,
                        "output_tokens": row.output_tokens,
                        "estimated_cost": str(row.estimated_cost)
                        if row.estimated_cost is not None
                        else None,
                    }
                    for row in usage
                ]
        finally:
            engine.dispose()
        return {
            "verified": True,
            "workspace_id": workspace_id,
            "research_run_id": run_id,
            "counts": counts,
            "usage": usage_evidence,
        }
    except Exception:
        raise RuntimeError(
            "Persisted-result verification failed; details suppressed to protect configuration."
        ) from None


def sanitized_evidence(payload: dict[str, Any], persistence: dict[str, Any]) -> dict[str, Any]:
    states: dict[str, int] = {}
    for finding in payload.get("findings", []):
        state = finding.get("verification_state")
        if isinstance(state, str):
            states[state] = states.get(state, 0) + 1
    return {
        "execution_status": "verified",
        "verified_at": datetime.now(UTC).isoformat(),
        "company_id": payload["company_id"],
        "research_run_id": payload["research_run_id"],
        "snapshot_id": payload["snapshot_id"],
        "report_id": payload["report_id"],
        "report_version": payload["report_version"],
        "source_count": len(payload.get("sources", [])),
        "sources": [
            {"canonical_url": row.get("canonical_url"), "publisher": row.get("publisher")}
            for row in payload.get("sources", [])
        ],
        "finding_count": len(payload.get("findings", [])),
        "verification_state_counts": states,
        "api_usage": persistence["usage"],
        "persistence": persistence,
        "langsmith_trace_verified": payload.get("langsmith_trace_submitted") is True
        and bool(payload.get("langsmith_trace_id")),
        "langsmith_trace_id": payload.get("langsmith_trace_id"),
        "human_review_required": payload.get("human_review_required") is True,
        "legal_reliance_permitted": payload.get("legal_reliance_permitted") is True,
        "credentials_or_tokens_saved": False,
        "raw_source_content_saved": False,
    }


def save_execution_evidence(evidence: dict[str, Any]) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = EVIDENCE_DIR / f"tesco_plc_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    temporary_path = output_path.with_suffix(".json.tmp")
    temporary_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    os.replace(temporary_path, output_path)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--webhook-url", default=DEFAULT_WEBHOOK)
    args = parser.parse_args()
    try:
        webhook_url = validate_webhook_url(args.webhook_url)
        supabase_url, public_key = load_supabase_config()
    except (ValueError, OSError):
        print(
            "Supabase or n8n configuration is invalid; check frontend/.env and the webhook URL.",
            file=sys.stderr,
        )
        return 2

    email = input("Supabase email: ").strip()
    password = getpass.getpass("Supabase application password (hidden): ")
    access_token = ""
    execution_token = ""
    try:
        with httpx.Client(follow_redirects=False) as client:
            try:
                access_token = sign_in_for_access_token(
                    client, supabase_url, public_key, email, password
                )
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            finally:
                password = ""
                email = ""

            try:
                has_workspace = verify_workspace(client, access_token)
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            if not has_workspace:
                print(
                    "The signed-in user does not have access to the configured research workspace.",
                    file=sys.stderr,
                )
                return 2

            confirmation = input(
                "This will make paid provider requests. Type RUN TESCO PLC RESEARCH to continue: "
            )
            if confirmation != "RUN TESCO PLC RESEARCH":
                print("Cancelled; no research request was sent.")
                return 0

            try:
                execution_token = issue_execution_grant(client, access_token)
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 2

            try:
                response = client.post(
                    webhook_url,
                    headers={"Content-Type": "application/json"},
                    json={"execution_token": execution_token},
                    timeout=90.0,
                )
            except httpx.HTTPError:
                print(
                    "n8n research request failed; verify that the local test webhook is listening.",
                    file=sys.stderr,
                )
                return 1
            if response.status_code >= 400:
                code = safe_error_code(response)
                suffix = f", code {code}" if code else ""
                print(
                    f"Research request failed (HTTP {response.status_code}{suffix}); "
                    "response details were suppressed.",
                    file=sys.stderr,
                )
                return 1
            try:
                raw_response = response.json()
            except ValueError:
                print(
                    "Research request returned a non-JSON response; response body was suppressed.",
                    file=sys.stderr,
                )
                return 1
            output = extract_research_response(raw_response)
            if output is None:
                print(
                    "n8n returned HTTP success without a FastAPI research result; "
                    f"response shape: {response_shape(raw_response)}. "
                    "No evidence file was written.",
                    file=sys.stderr,
                )
                return 1
            output = sanitize_response(output, access_token)
            try:
                persistence = verify_persisted_result(output, access_token)
                evidence = sanitized_evidence(output, persistence)
                evidence_path = save_execution_evidence(evidence)
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 1
            print(json.dumps(output, indent=2, ensure_ascii=False))
            print(f"Sanitized execution evidence saved to {evidence_path}")
            return 0
    finally:
        access_token = ""
        execution_token = ""


if __name__ == "__main__":
    raise SystemExit(main())
