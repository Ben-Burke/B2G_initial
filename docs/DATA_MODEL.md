# CoreB2G Data Model & API Reference

Auto-generated from `registry/b2g_registry.json`. Required parameters are marked with `*`.

## Top-Down FHIR Resource Precedence

```mermaid
flowchart TD
    Auth[Authentication API<br/>OAuth2 Bearer Token + ABN] --> Org[Organization<br/>Provider / ACO]
    Org --> HS[HealthcareService<br/>Aged Care Home / Outlet]
    HS --> RN[RegisteredNurseAttendance<br/>24/7 RN Reporting]
    HS --> QI[QuestionnaireResponse<br/>Quality Indicators]
    Org --> Client[Patient / Client]
    Client --> Assess[Assessment]
    Client --> Ref[Referral]
    Client --> Plan[SupportPlan]
```

## API Catalogue Summary

| API | Version | Base / Title | Endpoints |
| :--- | :--- | :--- | ---: |
| `Assessments Experience API` | `1.0.5` | Assessments Experience API | 1 |
| `Authentication Experience API` | `2.0.2` | Authentication Experience API | 4 |
| `Clients Experience API` | `1.1.11` | Clients Experience API | 4 |
| `Providers Experience API` | `2.2.15` | Providers Experience API | 4 |
| `Quality Indicators Experience API` | `2.0.15` | Quality Indicators Experience API | 6 |
| `Referrals Experience API` | `1.1.9` | Referrals Experience API | 1 |
| `Registered Nurses Experience API` | `3.0.9` | Registered Nurses Experience API | 3 |
| `Support Plans Experience API` | `1.0.11` | Support Plans Experience API | 6 |

---

## `Assessments Experience API` — Assessments Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/ClinicalImpression` | — | — | — |

## `Authentication Experience API` — Authentication Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/oauth2/access-tokens` | — | — | — |
| `POST` | `/oauth2/registration` | — | — | — |
| `PATCH` | `/oauth2/registration/{id}` | — | — | — |
| `DELETE` | `/oauth2/registration/{id}` | — | — | — |

## `Clients Experience API` — Clients Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/Patient` | — | — | — |
| `GET` | `/Patient/{id}` | — | — | — |
| `GET` | `/RelatedPerson` | — | — | — |
| `GET` | `/RelatedPerson/{id}` | — | — | — |

## `Providers Experience API` — Providers Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/Organization` | — | — | — |
| `GET` | `/Organization/{id}` | — | — | — |
| `GET` | `/HealthcareService` | — | — | — |
| `GET` | `/HealthcareService/{id}` | — | — | — |

## `Quality Indicators Experience API` — Quality Indicators Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/Questionnaire` | — | — | — |
| `GET` | `/Questionnaire/{id}` | — | — | — |
| `GET` | `/QuestionnaireResponse` | — | — | — |
| `POST` | `/QuestionnaireResponse` | — | — | — |
| `GET` | `/QuestionnaireResponse/{id}` | — | — | — |
| `PATCH` | `/QuestionnaireResponse/{id}` | — | — | — |

## `Referrals Experience API` — Referrals Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/ServiceRequest` | — | — | — |

## `Registered Nurses Experience API` — Registered Nurses Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/RegisteredNurseAttendance` | — | — | — |
| `GET` | `/RegisteredNurseAttendance/{id}` | — | — | — |
| `PATCH` | `/RegisteredNurseAttendance/{id}` | — | — | — |

## `Support Plans Experience API` — Support Plans Experience API

| Method | Path | Summary | Query Params | Headers |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/CarePlan` | — | — | — |
| `GET` | `/Coverage` | — | — | — |
| `GET` | `/Coverage/{id}` | — | — | — |
| `GET` | `/Condition/{id}` | — | — | — |
| `GET` | `/Goal/{id}` | — | — | — |
| `GET` | `/Task/{id}` | — | — | — |
