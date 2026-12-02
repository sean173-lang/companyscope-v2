# Round 1 n8n POC

The original n8n workflow demonstrates a one-time, short-lived authorization for a user-approved company research run. n8n receives an opaque capability and forwards it to FastAPI; provider credentials, database access and user JWTs remain server-side.

The React/FastAPI MVP builds on the same research service and persistence foundation, adding the workspace application and company-intelligence review experience. The browser MVP calls FastAPI directly; it is **not orchestrated by n8n**, and the existing n8n POC remains unchanged. See [`workflow.json`](../n8n/workflow.json) and [`workflow_documentation.md`](../n8n/workflow_documentation.md).
