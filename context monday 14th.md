# CoreB2G — Project Context Snapshot (2026-12-14)

**Repo:** `/home/ben/projects/sydneytech/B2G_initial` (`main`, private)

## Milestone: 113/113 Complete SVT WireMock Conformance Sweep
All 7 B2G Aged Care APIs now have automated SVT test harness runners passing 100%, with redacted request/response JSON evidence written to `call_logs/` (gitignored) and orchestrated via `scripts/run_all.sh`:

| Domain | API | SVT Base URL | Runner Script | Methods | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Provider** | Provider Management | `https://api-svt.health.gov.au/providers/v2` | `scripts/run_harness.py` | `GET` | **33/33 PASS** (`PMAPI-01`–`34`, excl. `13`) |
| **Workforce** | Registered Nurses | `https://api-svt.health.gov.au/registered-nurses/v3` | `scripts/run_rn_harness.py` | `GET`, `PATCH` | **22/22 PASS** (`RN-01`–`22`) |
| **Reporting** | Quality Indicators | `https://api-svt.health.gov.au/quality-indicators/v2` | `scripts/run_qi_harness.py` | `GET`, `POST`, `PATCH` | **17/17 PASS** (`QI-01`–`17`) |
| **Clinical/Care** | Support Plans | `https://api-svt.health.gov.au/support-plans/v1` | `scripts/run_support_plans.py` | `GET` | **13/13 PASS** (`SPAPI-01`–`13`) |
| **Clinical/Care** | Referral Management | `https://api-svt.health.gov.au/referrals/v1` | `scripts/run_referrals.py` | `GET` | **12/12 PASS** (`SRAPI-01`–`12`) |
| **Clinical/Care** | Assessments | `https://api-svt.health.gov.au/assessments/v1` | `scripts/run_assessments.py` | `GET` | **6/6 PASS** (`CLAPI-01`–`06`) |
| **Clinical/Care** | Client Management | `https://api-svt.health.gov.au/clients/v1` | `scripts/run_clients.py` | `GET` | **10/10 PASS** (`PATAPI-01`–`10`) |

## Key Technical Discoveries & SVT Quirks
* **WireMock Matching:** SVT matches exact request patterns (URI IDs, query params, headers, and JSON payloads) defined in the official `.xlsx` SVT Test Harnesses.
* **Header Requirements:**
  * `X-SVT-Access: false` — required across Provider Management and QI mock cases.
  * `X-Federated-Id` — seeded test identities vary by API (`Org1adminuser@b2g.com` for Provider; `eiams-svt-cr1030@health.gov.au` for RN & QI; `Org1user@b2g.com` / `Outlet1user@b2g.com`–`Outlet3user@b2g.com` for R14 clinical/client APIs). Invalid/omitted IDs drive `400`/`401`/`403` negative tests.
  * `X-Outlet-Id` — required for outlet-scoped queries (`OUT-1-FW-ORG1`, `OUT-1-FW-1111`, `OUT-1-FW-2222`, `OUT-1-FW-3333`).
  * `Accept: */*` — **mandatory for Assessments API** (`/ClinicalImpression`); sending `application/json` or `application/fhir+json` returns `406 Not Acceptable`.
* **Repeated Query Parameters:** Support Plans (`_include`) and Client Management (`_revinclude`) require passing query params as `list[tuple[str, str]]` so duplicate keys are preserved.
* **Wrapped JSON Responses:** Many FHIR responses (`Bundle`, `CarePlan`, `Coverage`, `Patient`, `RelatedPerson`, `ServiceRequest`, `ClinicalImpression`, `QuestionnaireResponse`) are returned inside a top-level JSON array (`[ { ... } ]`).
* **Spreadsheet Quirks:** QI request payloads live in separate `Mock-QI-XX-Request` tabs padded with non-breaking spaces (`\xa0`), stripped before `json.loads()`. R14 sheets vary slightly in column names (`Steps` vs `Steps*`, `Query Parameter` vs `Query Parameters`).
* **Domain Clarification:** Quality Indicators (`QuestionnaireResponse`) handles quarterly aggregate service-level metrics; client-level clinical and care records live in Clients, Referrals, Assessments, and Support Plans.

## Core Codebase State
* `core_b2g/config.py` — Loads `.env` base URLs for `authentication` and all 7 APIs (`provider`, `registered-nurses`, `qi`, `support-plans`, `referrals`, `assessments`, `clients`).
* `core_b2g/auth.py` — OAuth2 `client_credentials` token manager (`POST /authentication/v2/oauth2/access-tokens`).
* `core_b2g/client.py` — `B2GClient` supporting `GET`/`POST`/`PATCH` and `extra_headers` (with `None` stripping defaults for negative tests).
* `scripts/run_*.py` & `scripts/run_all.sh` — Individual API runners plus full regression script (uses `.venv/bin/python3`, fails fast on non-zero exit or `[FAIL]`).
* `test_harness/*.xlsx` — Official SVT Excel test harnesses for all 7 APIs, version-pinned in git.
* `docs/DATA_MODEL.md` — Generated API reference via `scripts/generate_data_model.py`.

## Next Phase: `EdgeAdapter` & Domain Layer
1. **Write-Path `EdgeAdapter`s (RN & QI):** Map legacy provider exports (CSV/Excel 24/7 RN rosters and quarterly QI tallies) into conformant `PATCH /RegisteredNurseAttendance/{id}` and `POST/PATCH /QuestionnaireResponse` payloads using the validated `call_logs/` schemas as ground truth.
2. **Read-Path Domain Helpers:** Add typed/unwrapped helper methods in `CoreB2G` to handle the top-level `[ { ... } ]` array quirk and chain client lookups (`Patient` → `ServiceRequest` → `ClinicalImpression` → `CarePlan`/`Coverage`/`Goal`/`Task`).
3. **Conformance Packaging:** Review `DesktopTest` scenarios (RN & QI) and bundle redacted `call_logs/` when preparing for formal B2G conformance assessment.
