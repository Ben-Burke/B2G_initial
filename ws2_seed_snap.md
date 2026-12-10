# CoreB2G — Workstream 2 Snapshot (2026-12-10)

**Repo:** `/home/ben/projects/sydneytech/B2G_initial` (`main`)

## Verified Working
* **OAuth2 Token Minting:** `POST /authentication/v2/oauth2/access-tokens` returns `201 Created` with `authorised: true`.
* **Working SVT Scope:** `dhac:b2g:all:all ACO:ABN:12345678910`
* **Seeded Org Hierarchy (from JWT `x-dohac:org_details`):**
  * `ACO-00001` — `EIAMS SVT Tier 1` (Organisation, Primary ABN `12345678910`)
  * `PRV-00001` — `EIAMS SVT Tier 2` (Registered Provider, Primary ABN `12345678910`)
  * `2-12J4XYT` — `TSTORG1 lxgynixr` (Aged Care Organisation)
* **Base API URLs:**
  * `B2G_PROVIDER_URL="https://api-svt.health.gov.au/providers/v2"`
  * `B2G_RN_URL="https://api-svt.health.gov.au/registered-nurses/v3"`

## Built & Ready
* `core_b2g/config.py`, `auth.py`, `client.py` — injects `Authorization`, `client_id`, `client_secret`, `X-Correlation-Id`, and `X-Federated-Id`.
* `core_b2g/cli.py` — supports `token`, `get <api> <path> -p k=v`, and `walk`.
* `registry/b2g_registry.json` & `scripts/generate_data_model.py` -> generated `docs/DATA_MODEL.md`.

## Current Blockers
1. **`X-Federated-Id` (`401` on `/providers/v2/Organization`):** Spec placeholder `B2GCMAPIUser@b2g.com` is rejected as not recognised for `ABN 12345678910`.
2. **Mock Scenario Matching (`400` on `/registered-nurses/v3/RegisteredNurseAttendance`):** SVT Mock Testing environment requires exact Test Harness scenario parameters.
3. **Portal Access:** `developer.health.gov.au` intermittently throwing `NET::ERR_CERT_AUTHORITY_INVALID` (DigiCert G5 chain issue).

## Next Steps (When Portal Is Back)
1. Pull the seeded `X-Federated-Id` for `ABN 12345678910` / `PRV-00001` and valid Test Harness scenario parameters from `developer.health.gov.au/s/api-testing`.
2. Update `B2G_FEDERATED_ID` in `.env` (and remove duplicate `B2G_PROVIDER_URL` / `B2G_RN_URL` lines).
3. Run `python3 -m core_b2g.cli walk` to verify live `200 OK` top-down FHIR retrieval (`Organization` -> `HealthcareService` -> `RegisteredNurseAttendance`).
