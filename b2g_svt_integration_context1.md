# Project Context: SydneyTech B2G Connector (SVT)

**Last Updated:** 2026-12-02  
**Project Path:** `/home/ben/projects/sydneytech/B2G_initial`  
**Primary Goal:** Authenticate with the Department of Health and Aged Care B2G Gateway in the Software Vendor Testing (SVT) environment (`API-SVT-V2`) to run API tests and pursue conformance assessment.

---

## 1. B2G Developer Portal Status

* **Where to check status & credentials:** Top-right **Profile Dropdown → APIs and subscriptions**.
* **Registered Software Product:** `SydneyTech B2G Connector`
  * **Production Software Version ID:** `3191bcea-3515-4726-8735-bde4c4bbd0df`
* **Client Application:** `SydneyTech B2G SVT`
* **Queued API Access Requests** (all attached to `SydneyTech B2G SVT`, Instance: `SVT-PUB` / `API-SVT-V2`):
  1. **Authentication API** (`API-SVT-V2: 20576300`) — `PENDING`
  2. **Provider Management API** (`API-SVT-V2 / 20578316`) — `PENDING`
  3. **Registered Nurses API** — `PENDING`
* **Support Escalation:** If approvals stall beyond a couple of business days, contact `support-developerportal@health.gov.au` (9am–5pm AEST).

---

## 2. Verified SVT Authentication Details

Gateway reachability and routing have been verified via both `curl` (`ping-endpoints.sh`) and Python (`get_token_latest.py`). Both return the expected `HTTP/2 401` (`"error": "Invalid client id or secret"`, `x-route-path: svt_authentication-v2`) while awaiting credential approval.

* **Token Endpoint:** `POST https://api-svt.health.gov.au/authentication/v2/oauth2/access-tokens`
* **Auth Method (SVT):** OAuth 2.0 `client_credentials` (`client_secret_post`)
* **Required Headers:**
  * `Content-Type: application/x-www-form-urlencoded`
  * `X-Correlation-Id: <UUIDv4>`
* **Form Body Fields:**
  * `grant_type=client_credentials`
  * `client_id=<FROM_PORTAL>`
  * `client_secret=<FROM_PORTAL>`
  * `scope=dhac:b2g:all:all ACO:ABN:123`

---

## 3. Local Environment & Configuration

* **Virtual Environment:** Clean `.venv` recreated in `B2G_initial` with `requests` and `python-dotenv` installed.
* **Working Script:** `get_token_latest.py` (uses `requests` + `dotenv`, no `jwt` dependency yet; `pyjwt` + `cryptography` will only be needed later for M2M `private_key_jwt`).
* **`.env` Structure & Reference IDs:**
  * `B2G_AUTH_URL="https://api-svt.health.gov.au/authentication/v2/oauth2/access-tokens"`
  * `B2G_SCOPE="dhac:b2g:all:all ACO:ABN:123"`
  * `B2G_PRIVATE_KEY_PATH="/home/ben/Downloads/M2M/svt_key.pem"`
  * `B2G_SVT_SOFTWARE_ID="SW-000003"`
  * `B2G_SVT_CONFORMANT_VERSION_ID="43431d63-e316-453b-b4b6-18da7b71a66c"`
  * `B2G_SVT_NONCONFORMANT_VERSION_ID="06d24b54-cbf8-4fe4-b7c1-c959aa6c3256"`
  * `B2G_PROD_SOFTWARE_VERSION_ID="3191bcea-3515-4726-8735-bde4c4bbd0df"`

---

## 4. Pending Action Items

### A. B2G Integration (Blocked on Portal Approval)
1. Wait for approval email / `PENDING` status to clear under **APIs and subscriptions**.
2. Copy **Client ID** and **Client Secret** from the key icon on `SydneyTech B2G SVT` into `.env`.
3. Run `python3 get_token_latest.py` to confirm `200 OK` token acquisition.

### B. Git & SSH Key Architecture Cleanup (Ready to Execute)
* **Current Issue:** `B2G_initial` remote is `github.com-sydneytech:Ben-Burke/B2G_initial.git` (needs upstream tracking via `git push -u origin main`). Both `github.com-personal` and `github.com-sydneytech` in `~/.ssh/config` currently point to `~/.ssh/sydneytech`, which authenticates as personal account `BernardBurke`.
* **Target Architecture:**
  1. Audit `~/.ssh/sydneytech.pub` fingerprint against GitHub (`BernardBurke` vs `Ben-Burke`).
  2. Generate a dedicated work key (`~/.ssh/id_ed25519_sydneytech`) and add its `.pub` to `Ben-Burke` on GitHub.
  3. Keep `includeIf` directory routing in `~/.gitconfig`, but replace `[url ...]` rewrites with `core.sshCommand = ssh -i ~/.ssh/<key> -o IdentitiesOnly=yes` in `~/projects/sydneytech/.gitconfig` and `~/projects/personal/.gitconfig`.
  4. Reset `B2G_initial` remote to standard `git@github.com:Ben-Burke/B2G_initial.git`, push with `git push -u origin main`, and remove old host aliases from `~/.ssh/config`.

---

## 5. Notes from Other Branch / New Direction
<!-- Append the Markdown summary from your other branch and your new overnight direction below -->
## B2G SVT Integration Handoff — 2026-12-01 / 2026-12-02

### 1. Portal & Approved API Contracts (`SVT-PUB`)
* **Software Product:** `SydneyTech B2G Connector` (Prod Version GUID: `3191bcea-3515-4726-8735-bde4c4bbd0df`)
* **Client Application:** `SydneyTech B2G SVT` (single app shared across all 3 APIs; managed under **Top-right Profile → APIs and subscriptions**)
* **Approved Contracts:**
  * **Authentication API:** `API-SVT-V2: 20576300` (Base Rate Limit) — **Approved**
  * **Provider Management API:** `API-SVT-V2: 20578316` (Base Rate Limit) — **Approved**
  * **Registered Nurses API:** `API-SVT-V3: 20578315` (SLA Base Rate Limiting) — **Approved**

### 2. Verified SVT Endpoints
* **Auth (`POST`):** `https://api-svt.health.gov.au/authentication/v2/oauth2/access-tokens`
* **Provider Management (`GET`):** `https://api-svt.health.gov.au:443/providers/v2/Organization`
* **Registered Nurses (`GET`):** `https://api-svt.health.gov.au/registered-nurses/v3/RegisteredNurseAttendance?abn=<SVT_ABN>`

### 3. Key Technical Findings & Decisions
* **Auth Flow:** Using OAuth2 `client_credentials` (`client_secret_post`) for SVT testing. M2M `private_key_jwt` (`svt_key.pem`) deferred for later.
* **MuleSoft `Client-ID-Enforcement` Policy:** `client_id` and `client_secret` **must** be passed in the HTTP **headers** on *every* request (both the OAuth2 token call and business API calls), in addition to the OAuth2 POST form body. Missing headers return `401` (`Invalid client id or secret`).
* **Token Response Code:** The Auth endpoint returns **`HTTP 201 Created`** (not `200 OK`) with a signed JWT Bearer token (`expires_in: 299`). Scripts must check `status_code in (200, 201)`.
* **Required Headers:**
  * All requests: `X-Correlation-Id` (UUIDv4), `client_id`, `client_secret`
  * Auth request: `Content-Type: application/x-www-form-urlencoded`
  * Business APIs: `Authorization: Bearer <token>`, `Accept: application/json`
* **FHIR Backends Confirmed Live:** Both Provider Management and Registered Nurses return structured FHIR `OperationOutcome` JSON responses.

### 4. Local Repo, Environment & Script State
* **Path:** `/home/ben/projects/sydneytech/B2G_initial`
* **Git Remote:** `origin` → `github.com-sydneytech:Ben-Burke/B2G_initial.git` (`main` upstream tracking set via `git push -u origin main`)
* **Python `.venv`:** Recreated cleanly with `requests` and `python-dotenv` (`pyjwt` / `cryptography` not yet needed).
* **Active Files:**
  * `.env` — Holds `B2G_AUTH_URL`, `B2G_CLIENT_ID`, `B2G_CLIENT_SECRET`, `B2G_SCOPE`, `B2G_PROVIDER_URL`, `B2G_RN_URL`, plus deferred SVT harness IDs (`SW-000003`, conformant `43431d63-e316-453b-b4b6-18da7b71a66c`, nonconformant `06d24b54-cbf8-4fe4-b7c1-c959aa6c3256`).
  * `ping-endpoints.sh` — Verified `curl` liveness test against Auth SVT.
  * `get_token_latest.py` — Successfully acquires live SVT Bearer tokens (`201 Created`).
  * `test_b2g_apis.py` — Acquires token and executes authenticated `GET` calls against Provider Management and Registered Nurses.

### 5. Current Blocker & Next Step
* **Blocker (Invalid/Unseeded SVT ABN):**
  * `ACO:ABN:123` authenticates as `TESTABN` but skips enrichment (`No PROV2 ABN found [123]`).
  * `ACO:ABN:48000026219` (HammondCare from older M2M cert store) is not mapped to an Aged Care Organization in SVT (`401 Unauthorized` on `/Organization`).
  * `/RegisteredNurseAttendance` returned `400 Bad Request` until `?abn=<ABN>` is appended.
* **Next Step:** Retrieve a pre-seeded synthetic SVT Test ABN from the B2G Portal (**API testing → Test Harness / SVT Test Data** docs or API console examples), update `B2G_SCOPE` and `B2G_RN_URL` in `.env`, decode `x-dohac:org_details` from the JWT to confirm enrichment, and re-run `python3 test_b2g_apis.py` for `200 OK` on both APIs.
