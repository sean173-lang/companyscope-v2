import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.configure_n8n_retention import configure_retention


def _database(*, active_workflows: list[dict] | None = None) -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE workflow_entity ("
        "id TEXT PRIMARY KEY, name TEXT, active INTEGER, nodes TEXT, settings TEXT, "
        "versionId TEXT, activeVersionId TEXT)"
    )
    connection.execute(
        "CREATE TABLE workflow_history ("
        "workflowId TEXT, versionId TEXT, settings TEXT, PRIMARY KEY (workflowId, versionId))"
    )
    for index, workflow in enumerate(active_workflows or [
        {
            "id": "synthetic-companyscope-workflow",
            "name": "CompanyScope synthetic test workflow",
            "active": True,
            "nodes": [
                {
                    "type": "n8n-nodes-base.webhook",
                    "parameters": {"path": "companyscope/round1/research"},
                },
                {
                    "type": "n8n-nodes-base.httpRequest",
                    "parameters": {
                        "url": "http://127.0.0.1:8011/api/v1/research/execute"
                    },
                },
            ],
            "settings": {"executionOrder": "v1", "binaryMode": "separate"},
        }
    ]):
        connection.execute(
            "INSERT INTO workflow_entity VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                workflow.get("id", f"synthetic-{index}"),
                workflow["name"],
                int(workflow["active"]),
                json.dumps(workflow["nodes"]),
                json.dumps(workflow["settings"]),
                workflow.get("version_id", f"version-{index}"),
                workflow.get("active_version_id", f"version-{index}"),
            ),
        )
        connection.execute(
            "INSERT INTO workflow_history VALUES (?, ?, ?)",
            (
                workflow.get("id", f"synthetic-{index}"),
                workflow.get("version_id", f"version-{index}"),
                json.dumps(workflow.get("published_settings", workflow["settings"])),
            ),
        )
    connection.commit()
    return connection


def test_apply_sets_only_retention_fields_and_preserves_workflow_settings() -> None:
    connection = _database()
    try:
        changed = configure_retention(connection, apply=True)
        result = connection.execute("SELECT settings FROM workflow_entity").fetchone()
        settings = json.loads(result[0])
        history_result = connection.execute("SELECT settings FROM workflow_history").fetchone()
        published_settings = json.loads(history_result[0])
        assert changed == 2
        assert settings["executionOrder"] == "v1"
        assert settings["binaryMode"] == "separate"
        assert settings["saveDataErrorExecution"] == "none"
        assert settings["saveDataSuccessExecution"] == "none"
        assert settings["saveExecutionProgress"] is False
        assert settings["saveManualExecutions"] is False
        assert published_settings == settings
        assert configure_retention(connection, apply=True) == 0
    finally:
        connection.close()


def test_refuses_to_update_multiple_active_companyscope_workflows() -> None:
    first = {
        "name": "CompanyScope first",
        "active": True,
        "nodes": [
            {
                "type": "n8n-nodes-base.webhook",
                "parameters": {"path": "companyscope/round1/research"},
            },
            {
                "type": "n8n-nodes-base.httpRequest",
                "parameters": {
                    "url": "http://127.0.0.1:8011/api/v1/research/execute"
                },
            },
        ],
        "settings": {},
    }
    second = {**first, "name": "CompanyScope second"}
    connection = _database(active_workflows=[first, second])
    try:
        with pytest.raises(RuntimeError, match="exactly one active"):
            configure_retention(connection, apply=True)
    finally:
        connection.close()


def test_refuses_to_update_workflow_with_unexpected_route() -> None:
    workflow = {
        "name": "CompanyScope unrelated",
        "active": True,
        "nodes": [{"type": "n8n-nodes-base.webhook", "parameters": {"path": "other"}}],
        "settings": {},
    }
    connection = _database(active_workflows=[workflow])
    try:
        with pytest.raises(RuntimeError, match="does not match"):
            configure_retention(connection, apply=True)
    finally:
        connection.close()


def test_updates_published_version_settings_when_draft_is_already_configured() -> None:
    workflow = {
        "name": "CompanyScope published recovery",
        "active": True,
        "nodes": [
            {
                "type": "n8n-nodes-base.webhook",
                "parameters": {"path": "companyscope/round1/research"},
            },
            {
                "type": "n8n-nodes-base.httpRequest",
                "parameters": {
                    "url": "http://127.0.0.1:8011/api/v1/research/execute"
                },
            },
        ],
        "settings": {
            "saveDataErrorExecution": "none",
            "saveDataSuccessExecution": "none",
            "saveExecutionProgress": False,
            "saveManualExecutions": False,
        },
        "published_settings": {"executionOrder": "v1"},
    }
    connection = _database(active_workflows=[workflow])
    try:
        assert configure_retention(connection, apply=True) == 1
        current = json.loads(
            connection.execute("SELECT settings FROM workflow_entity").fetchone()[0]
        )
        published = json.loads(
            connection.execute("SELECT settings FROM workflow_history").fetchone()[0]
        )
        assert current["saveDataErrorExecution"] == "none"
        assert published["saveDataErrorExecution"] == "none"
        assert published["executionOrder"] == "v1"
    finally:
        connection.close()
