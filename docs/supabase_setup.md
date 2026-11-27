# Supabase setup guide (not provisioned)

This guide describes a future hosted setup. No Supabase project, database, or credential is created by this repository phase.

1. Create a Supabase project in the approved organization and region. Review residency, backup, retention, and contractual requirements before putting client data there.
2. Keep the project URL and any server-side database credentials in backend secret storage. `frontend/.env` may contain only intentionally public frontend configuration; never put database DSNs, OpenAI/OpenRegister/Companies House/Tavily/LangSmith/n8n credentials, or a service-role key in a `VITE_` variable.
3. Provision two database roles using the Supabase SQL editor or approved administrative workflow. Use a dedicated migration login with DDL privileges and a separate runtime role with no ownership, superuser, role-creation, database-creation, or RLS-bypass capabilities. Set passwords outside version control. Review Supabase role limits and connection pooling requirements before deployment.
4. Set `COMPANYSCOPE_DATABASE_URL` server-side to a Psycopg 3 URL such as `postgresql+psycopg://...`. Use Supabase's recommended connection/pooler endpoint for the deployment's networking mode and TLS settings.
5. Run Alembic migrations from `backend/` with the migration DSN. Inspect the migration and confirm the RLS policies exist before allowing application access.
6. Configure the backend runtime with its least-privilege application DSN. The backend must verify Supabase access tokens and set transaction-local JWT claims before database work. This authentication middleware is not implemented in Phase 2A.
7. Verify policies with authenticated workspace members and negative tests for users with no membership, another workspace, inactive membership, and anonymous requests. Confirm the runtime role cannot disable RLS or read across workspaces.
8. Enable backups and monitoring, choose retention/deletion controls, and check that logs contain no DSNs, tokens, raw source documents, or unnecessary personal data.

The `workspace_members` table maps Auth user UUIDs to workspaces. The migration enables RLS and installs Supabase-specific policies only when `auth.uid()` exists. If migrations run on ordinary PostgreSQL without Supabase Auth, RLS is enabled without an access policy and non-owner roles have no tenant access. The API currently exposes no company-data routes.

Use `.env.example` as a list of configuration names only. `replace-me` values are inert placeholders, not usable credentials.
