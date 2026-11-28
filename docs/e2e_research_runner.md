# Interactive end-to-end research runner

`backend/scripts/run_tesco_e2e.py` remains the existing regression runner and can now be used for any Companies House company returned by the authenticated registry candidate endpoint. It accepts a company name or a UK registration number. It does not run AI research until the exact candidate has been selected and the user types a registration-specific confirmation.

## Prerequisites

- Alembic head is applied to the hosted database.
- FastAPI is running on `127.0.0.1:8011`.
- The CompanyScope production webhook is active in the existing local n8n profile on port 5678.
- The signed-in user belongs to the configured workspace.
- `frontend/.env` contains the Supabase URL and public publishable key; provider credentials stay in the backend environment.

## Run

From the project root, start with an interactive company-name or registration-number prompt:

```bash
.venv/bin/python backend/scripts/run_tesco_e2e.py
```

Or pass the initial registry query (the exact candidate still must be selected interactively):

```bash
.venv/bin/python backend/scripts/run_tesco_e2e.py --company-query "Tesco"
.venv/bin/python backend/scripts/run_tesco_e2e.py --company-query "00445790"
```

The runner prompts for Supabase email and hidden application password, verifies the configured workspace, and queries the authenticated Companies House candidate endpoint. It prints each returned official name, registration number, jurisdiction, address, status and incorporation date where available. Select by displayed list number or exact registration number. It does not guess among subsidiaries or accept a registration number that was not in the returned candidate list.

The runner then displays the selected legal entity and requires the exact phrase `RUN RESEARCH <registration-number>`. A mismatch cancels before grant issuance. After confirmation, FastAPI issues the short-lived single-use capability bound to the authenticated user, workspace and selected entity. n8n receives only that capability. The Supabase JWT remains between the runner and FastAPI.

## Output and cost boundary

Candidate discovery makes a Companies House lookup but does not call Tavily or OpenAI, create a grant, or persist research. Confirmed research calls the configured research providers and may incur usage; request approval before confirming a Tavily-backed run. Successful execution evidence is named using the jurisdiction and registration number and omits credentials, tokens, report prose, and raw source content.

The current authenticated candidate endpoint supports Companies House (`GB`). German research remains supported by the application engine, but this runner does not offer OpenRegister candidate selection because the existing registry search endpoint does not expose OpenRegister candidates. No German run should be performed by treating an unselected name as an exact registration identity.

The legacy Tesco regression case remains covered in `backend/tests/test_tesco_e2e_runner.py`, including the selected registration `00445790` and token-only n8n handoff.
