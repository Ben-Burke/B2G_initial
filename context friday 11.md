# CoreB2G — Project Context Snapshot (2026-12-11)

**Repo:** `/home/ben/projects/sydneytech/B2G_initial` (`main`)

## Milestone: 72/72 SVT WireMock Conformance Sweep
Automated test harness runners built and passing across all three core aged care reporting APIs, with redacted request/response conformance evidence saved to `call_logs/` (gitignored):

| API | Base URL (SVT) | Runner Script | Result |
| :--- | :--- | :--- | :--- |
| **Provider Management** | `https://api-svt.health.gov.au/providers/v2` | `scripts/run_harness.py` | **33/33 PASS** (`PMAPI-01`–`34`, excl. `13`) |
| **Registered Nurses** | `https://api-svt.health.gov.au/registered-nurses/v3` | `scripts/run_rn_harness.py` | **22/22 PASS** (`RN-01`–`22`, `GET` & `PATCH`) |
| **Quality Indicators** | `https://api-svt.health.gov.au/quality-indicators/v2` | `scripts/run_qi_harness.py` | **17/17 PASS** (`QI-01`–`17`, `GET`, `POST`, `PATCH`) |

## Key Technical Discoveries
* **SVT Architecture:** Backed by WireMock matching exact request patterns (headers, URI IDs, query params, and JSON bodies) from the downloadable Excel SVT Test Harnesses in `test_harnesses/`.
* **Required / Seeded Headers:**
  * `X-SVT-Access: false` (required across Provider Management and QI mock cases).
  * `X-Federated-Id`: `Org1adminuser@b2g.com` (Provider Management) and `eiams-svt-cr1030@health.gov.au` (RN & QI); omitting or passing invalid IDs triggers expected `400`/`401`/`403` negative tests.
  * `X-Outlet-Id: OUT-1-FW-ORG1` (required for `HealthcareService` outlet queries).
* **Response Quirks:** Several FHIR `Bundle` and `QuestionnaireResponse` payloads are wrapped inside a top-level JSON array (`[ { ... } ]`).
* **QI Harness Quirk:** Large request payloads live in separate `Mock-QI-XX-Request` worksheets padded with non-breaking spaces (`\xa0`), which `run_qi_harness.py` strips before `json.loads()`.
* **Domain Note:** Quality Indicators (`QuestionnaireResponse`) tracks quarterly aggregate service-level metrics (pressure injuries, falls, weight loss, restraint, meds, consumer experience), not individual clinician progress notes.

## Core Codebase State
* `core_b2g/config.py` — Loads `.env` URLs for `authentication`, `provider`, `registered-nurses`, and `qi`.
* `core_b2g/auth.py` — OAuth2 `client_credentials` token manager (`POST /authentication/v2/oauth2/access-tokens`).
* `core_b2g/client.py` — `B2GClient` supporting `extra_headers` (with `None` values stripping default headers for negative tests) across `request()`, `get()`, `post()`, and `patch()`.
* `scripts/generate_data_model.py` — Generates `docs/DATA_MODEL.md` from `registry/b2g_registry.json` (handles list or dict `apis` schema).

## Next Steps
1. **Inspect QI Structure:** Review `call_logs/qi_*/QI-02.json` (`Questionnaire/QC-020`) and `QI-04` (`POST /QuestionnaireResponse`) to map out the exact quarterly reporting schema.
2. **Build First `EdgeAdapter`:** Transform a legacy CSV/Excel source (e.g., 24/7 RN roster or QI tally sheet) into a conformant `PATCH /RegisteredNurseAttendance/{id}` or `POST /QuestionnaireResponse` payload.
3. **Optional Expansion:** Pull SVT Test Harnesses for remaining APIs (Clients, Assessments, Referrals, Support Plans) if/when needed for client-level workflows.