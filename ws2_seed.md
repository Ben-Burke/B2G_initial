# Workstream 2 Seed: B2G OAS Data Model & Top-Down Query Tool

**Project:** SydneyTech `CoreB2G` Connector  
**Repo Path:** `/home/ben/projects/sydneytech/B2G_initial`  
**Environment:** Linux Mint, Python 3 (`.venv` with `requests`, `python-dotenv`), Bash  
**Architecture Vision:** Two-tier design separating `CoreB2G` (conformant FHIR/B2G API engine that understands object precedence, auth, and validation) from `EdgeAdapters` (provider-specific ETL for Excel, Access, and legacy rostering systems).

---

## 1. Completed Baseline (Workstream 1 + Prep)
* **SVT Gateway Verified:** `https://api-svt.health.gov.au`
* **API Registrations:** Registered `SydneyTech B2G SVT` across the full B2G API catalogue.
* **OAS Specs Downloaded & Unzipped:** All 8 MuleSoft Exchange OAS packages are unzipped locally under `specs/`:
  * `specs/assessments`
  * `specs/authentication`
  * `specs/clients`
  * `specs/provider`
  * `specs/qi`
  * `specs/referrals`
  * `specs/registered-nurses`
  * `specs/support-plans`
* **Package Layout Note:** Each folder contains a MuleSoft Exchange export (a root OpenAPI `.json`/`.yaml` file, external `$ref` folders like `parameters/` and `responses/`, `exchange.json` metadata, and `exchange_modules/`).
* **Critical Gateway Mechanics Proven:**
  * **Auth Endpoint:** `POST /authentication/v2/oauth2/access-tokens` (`client_credentials`, `client_secret_post`) returns **`HTTP 201 Created`** (not `200`) with a JWT Bearer token (`expires_in: 299`).
  * **MuleSoft `Client-ID-Enforcement`:** `client_id` and `client_secret` **must** be sent in HTTP headers on *every* request (both Auth and business APIs).
  * **Required Headers:** `X-Correlation-Id` (UUIDv4), `client_id`, `client_secret`, plus `Authorization: Bearer <token>` and `Accept: application/json` on business calls.
  * **FHIR Backends:** Confirmed live; returning structured FHIR `OperationOutcome` JSON.
* **Carryover Item:** Still need to plug a pre-seeded synthetic **SVT Test ABN** from the B2G Portal Test Harness docs into `.env` (`B2G_SCOPE` and query params) to get `200 OK` live data instead of `401`/`400`.

---

## 2. Workstream 2 Objectives
1. **Build an OAS Parser (`parse_oas.py`):** Crawl all 8 subfolders in `specs/`, resolve relative `$ref` files (`parameters/`, `responses/`, and any schema fragments), ignore `exchange.json` and governance `ruleset.yaml` noise, and output a clean local registry of endpoints, headers, query parameters, and schemas.
2. **Construct the Unified Data Model:** Map the object hierarchy and dependencies across all 8 APIs (e.g., `Organization` -> `Location` -> `HealthcareService` -> compliance & client resources).
3. **Build a General-Purpose Top-Down Query Tool:**
   * Modular Python client/CLI that handles token acquisition/caching (`299s` TTL), MuleSoft headers, and `X-Correlation-Id` automatically.
   * Supports top-down querying of live SVT data across all mapped objects and their relationships.
   * **Design Constraint:** Structure the client, models, and config cleanly so this exact foundation scales directly into Workstream 3 (full `POST`/`PUT`/`PATCH` CRUD) and is easy for two junior/mid developers to clone and run.

---

## 3. Immediate First Steps for This Thread
1. Inspect the attached sample root OAS files and write `parse_oas.py` to crawl `specs/` locally.
2. Review the generated endpoint/entity summary and map the cross-API object precedence.
3. Confirm a seeded SVT Test ABN and run the first live top-down query against `provider` and `registered-nurses`.