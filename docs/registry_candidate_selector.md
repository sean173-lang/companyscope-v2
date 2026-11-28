# Registry candidate selector

## User flow

The UK research form queries Companies House after the user pauses typing for 350 ms. Users can enter a company name or a registration number. Results show the official name, registration number, GB jurisdiction, registered-office address snippet, company status, and incorporation date when Companies House includes those fields. A direct registration-number lookup returns the full Companies House profile fields where available.

The user must select one result. The research request carries that selected registration number and canonical name; the backend retrieves that exact Companies House profile. It does not resolve the selected entity again by a fuzzy or suffix-stripped name. A GB research stream without a selected registration number is rejected before any registry, Tavily, or OpenAI research stages begin. The existing explicit confirmation checkbox is required before the selected entity proceeds to Tavily and OpenAI.

The selector sends authenticated requests with the verified Supabase bearer token and workspace header to:

```text
GET /api/v1/registry/companies?query=<name-or-registration-number>
```

The endpoint is workspace-authenticated, does not store candidate search terms or results, and only contacts Companies House. Search responses contain up to ten distinct ranked candidates. The endpoint limits each authenticated user to 30 requests per 60 seconds per API process; the frontend debounces requests and aborts superseded searches. A 429 response includes `Retry-After`.

The in-memory limiter is process-local. Deployments with multiple API workers or replicas need a shared rate-limit store before relying on it as a global quota. Companies House may omit address or status fields from search records; the UI labels missing fields as not reported rather than fabricating values.

## Safety behavior

- The selector presents every returned candidate instead of choosing the first result.
- Selecting a candidate stores its registration number in frontend state; changing the query clears the selection and research confirmation.
- Research submission is disabled until a UK candidate is selected and the user authorizes research.
- The backend fetches the selected registration number and verifies that the profile returns the same number before beginning Tavily or OpenAI analysis.
- Legacy exact-name research calls continue to work only when Companies House returns one exact normalized legal name. Non-exact names are not automatically mapped to a subsidiary or parent.
- Germany continues to use the existing OpenRegister path. The Companies House selector is UK-specific.

## Verification

Backend regression tests cover authenticated candidate search, query result mapping, direct registration-number lookup, per-user rate limiting, exact matching, ambiguous matches, and rejection of UK research without a selected candidate. The frontend build and TypeScript checks cover the accessible combobox implementation. No Tavily or OpenAI request is made by candidate search.
