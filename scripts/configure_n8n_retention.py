#!/usr/bin/env python3
"""Apply execution-data suppression to the existing active CompanyScope workflow.

This is a narrow recovery tool for an existing n8n profile whose live workflow was
missing the per-workflow retention settings. It never changes nodes, credentials,
workflow activation, or other profile data. Stop n8n with the protected launcher
before using --apply; --dry-run is read-only.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

PROFILE_DATABASE = Path.home() / ".n8n" / "database.sqlite"
EXPECTED_WEBHOOK_PATH = "companyscope/round1/research"
EXPECTED_FASTAPI_URL = "http://127.0.0.1:8011/api/v1/research/execute"
CONFIRMATION = "APPLY COMPANY SCOPE N8N RETENTION SETTINGS"
RETENTION_SETTINGS: dict[str, Any] = {
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
}


def _active_workflow(
    connection: sqlite3.Connection,
) -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    rows = connection.execute(
        "SELECT id, versionId, activeVersionId, nodes, settings FROM workflow_entity "
        "WHERE active = 1 AND name LIKE 'CompanyScope%'"
    ).fetchall()
    if len(rows) != 1:
        raise RuntimeError(
            "Expected exactly one active CompanyScope workflow in the existing profile."
        )
    workflow_id, version_id, active_version_id, raw_nodes, raw_settings = rows[0]
    if not active_version_id or version_id != active_version_id:
        raise RuntimeError("The active CompanyScope workflow version is inconsistent.")
    try:
        nodes = json.loads(raw_nodes)
        settings = json.loads(raw_settings) if isinstance(raw_settings, str) else raw_settings
    except (TypeError, ValueError) as exc:
        raise RuntimeError("The active CompanyScope workflow configuration is unreadable.") from exc
    if not isinstance(nodes, list) or not isinstance(settings, dict):
        raise TypeError("The active CompanyScope workflow configuration has an unexpected shape.")

    has_webhook = any(
        isinstance(node, dict)
        and node.get("type") == "n8n-nodes-base.webhook"
        and node.get("parameters", {}).get("path") == EXPECTED_WEBHOOK_PATH
        for node in nodes
    )
    has_fastapi = any(
        isinstance(node, dict)
        and node.get("type") == "n8n-nodes-base.httpRequest"
        and node.get("parameters", {}).get("url") == EXPECTED_FASTAPI_URL
        for node in nodes
    )
    if not has_webhook or not has_fastapi:
        raise RuntimeError(
            "The active CompanyScope workflow does not match the expected research route."
        )
    history_rows = connection.execute(
        "SELECT settings FROM workflow_history WHERE workflowId = ? AND versionId = ?",
        (workflow_id, active_version_id),
    ).fetchall()
    if len(history_rows) != 1:
        raise RuntimeError("The published CompanyScope workflow version was not found uniquely.")
    try:
        published_settings = json.loads(history_rows[0][0])
    except (TypeError, ValueError) as exc:
        raise RuntimeError("The published CompanyScope workflow settings are unreadable.") from exc
    if not isinstance(published_settings, dict):
        raise TypeError("The published CompanyScope workflow settings have an unexpected shape.")
    return str(workflow_id), str(active_version_id), settings, published_settings


def configure_retention(connection: sqlite3.Connection, *, apply: bool) -> int:
    workflow_id, version_id, settings, published_settings = _active_workflow(connection)
    target_rows = [
        ("workflow_entity", settings),
        ("workflow_history", published_settings),
    ]
    updates = [
        (table, {**current, **RETENTION_SETTINGS})
        for table, current in target_rows
        if any(current.get(key) != value for key, value in RETENTION_SETTINGS.items())
    ]
    if not apply or not updates:
        return len(updates)

    connection.execute("BEGIN IMMEDIATE")
    try:
        for table, updated in updates:
            serialized = json.dumps(updated, separators=(",", ":"), sort_keys=True)
            if table == "workflow_entity":
                result = connection.execute(
                    "UPDATE workflow_entity SET settings = ? "
                    "WHERE id = ? AND active = 1 AND activeVersionId = ?",
                    (serialized, workflow_id, version_id),
                )
                stored = connection.execute(
                    "SELECT settings FROM workflow_entity WHERE id = ? AND active = 1",
                    (workflow_id,),
                ).fetchone()
            else:
                result = connection.execute(
                    "UPDATE workflow_history SET settings = ? "
                    "WHERE workflowId = ? AND versionId = ?",
                    (serialized, workflow_id, version_id),
                )
                stored = connection.execute(
                    "SELECT settings FROM workflow_history WHERE workflowId = ? AND versionId = ?",
                    (workflow_id, version_id),
                ).fetchone()
            if result.rowcount != 1:
                raise RuntimeError("The active CompanyScope workflow changed during the update.")
            stored_settings = json.loads(stored[0]) if stored else {}
            if any(stored_settings.get(key) != value for key, value in RETENTION_SETTINGS.items()):
                raise RuntimeError("The n8n workflow retention settings did not persist correctly.")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return len(updates)


def _n8n_is_running() -> bool:
    try:
        result = subprocess.run(
            ["lsof", "-nP", "-t", "-iTCP:5678", "-sTCP:LISTEN"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        raise RuntimeError("Could not check whether n8n is running.") from None
    return bool(result.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--dry-run", action="store_true")
    action.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    if not PROFILE_DATABASE.is_file():
        print("Existing n8n profile database was not found.")
        return 2
    if args.apply:
        if _n8n_is_running():
            print("Stop n8n with scripts/start_n8n.sh before applying the workflow settings.")
            return 2
        try:
            confirmation = input(f'Type "{CONFIRMATION}" to continue: ')
        except (EOFError, KeyboardInterrupt):
            print("Cancelled; no n8n data was changed.")
            return 2
        if confirmation != CONFIRMATION:
            print("Cancelled; no n8n data was changed.")
            return 2

    try:
        connection = sqlite3.connect(
            f"file:{PROFILE_DATABASE}?mode={'ro' if args.dry_run else 'rw'}",
            uri=True,
            timeout=5,
        )
        try:
            changed = configure_retention(connection, apply=args.apply)
        finally:
            connection.close()
    except (sqlite3.Error, RuntimeError) as exc:
        print(f"n8n retention configuration failed safely: {exc}")
        return 1

    if args.dry_run:
        print(f"Dry run complete; {changed} active workflow versions need retention updates.")
    else:
        print(
            "Applied four execution-retention settings to each active CompanyScope "
            f"workflow version; changed={changed}."
        )
        print(
            "Workflow nodes, activation, credentials, and other profile data were left untouched."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
