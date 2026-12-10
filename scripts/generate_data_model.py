#!/usr/bin/env python3
"""Generate docs/DATA_MODEL.md from registry/b2g_registry.json."""

import json
from pathlib import Path

REGISTRY_PATH = Path("registry/b2g_registry.json")
OUTPUT_PATH = Path("docs/DATA_MODEL.md")

HIERARCHY_MERMAID = """```mermaid
flowchart TD
    Auth[Authentication API<br/>OAuth2 Bearer Token + ABN] --> Org[Organization<br/>Provider / ACO]
    Org --> HS[HealthcareService<br/>Aged Care Home / Outlet]
    HS --> RN[RegisteredNurseAttendance<br/>24/7 RN Reporting]
    HS --> QI[QuestionnaireResponse<br/>Quality Indicators]
    Org --> Client[Patient / Client]
    Client --> Assess[Assessment]
    Client --> Ref[Referral]
    Client --> Plan[SupportPlan]
```"""


def format_params(params: list | dict | None, location: str) -> str:
    if not params:
        return "—"
    items = params.values() if isinstance(params, dict) else params
    matched = []
    for p in items:
        if not isinstance(p, dict):
            continue
        if p.get("in") == location:
            name = p.get("name", "?")
            req = "*" if p.get("required") else ""
            matched.append(f"`{name}`{req}")
    return ", ".join(matched) if matched else "—"


def iter_endpoints(api_data: dict):
    """Yield (method, path, meta) regardless of whether registry stores paths or endpoint list."""
    endpoints = api_data.get("endpoints")
    if isinstance(endpoints, list):
        for ep in endpoints:
            if isinstance(ep, dict):
                yield (
                    ep.get("method", "GET").upper(),
                    ep.get("path", ""),
                    ep,
                )
        return

    paths = api_data.get("paths", {})
    if isinstance(paths, dict):
        for path, methods in paths.items():
            if not isinstance(methods, dict):
                continue
            for method, meta in methods.items():
                if method.lower() in {"get", "post", "put", "patch", "delete"}:
                    yield method.upper(), path, meta if isinstance(meta, dict) else {}


def normalize_apis(raw) -> list[tuple[str, dict]]:
    """Normalize registry root (dict or list) into sorted (api_name, api_data) pairs."""
    apis = raw.get("apis", raw) if isinstance(raw, dict) else raw

    if isinstance(apis, dict):
        return sorted(
            ((k, v) for k, v in apis.items() if isinstance(v, dict)),
            key=lambda x: x[0],
        )

    if isinstance(apis, list):
        pairs = []
        for idx, item in enumerate(apis):
            if not isinstance(item, dict):
                continue
            name = (
                item.get("api")
                or item.get("name")
                or item.get("id")
                or item.get("title")
                or f"api_{idx}"
            )
            pairs.append((str(name), item))
        return sorted(pairs, key=lambda x: x[0])

    return []


def main() -> None:
    if not REGISTRY_PATH.exists():
        raise FileNotFoundError(f"Registry not found at {REGISTRY_PATH}")

    raw = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    api_pairs = normalize_apis(raw)

    lines = [
        "# CoreB2G Data Model & API Reference",
        "",
        "Auto-generated from `registry/b2g_registry.json`. Required parameters are marked with `*`.",
        "",
        "## Top-Down FHIR Resource Precedence",
        "",
        HIERARCHY_MERMAID,
        "",
        "## API Catalogue Summary",
        "",
        "| API | Version | Base / Title | Endpoints |",
        "| :--- | :--- | :--- | ---: |",
    ]

    api_sections: list[str] = []

    for api_name, api_data in api_pairs:
        title = api_data.get("title") or api_data.get("info", {}).get("title") or api_name
        version = api_data.get("version") or api_data.get("info", {}).get("version") or "—"
        eps = list(iter_endpoints(api_data))

        lines.append(f"| `{api_name}` | `{version}` | {title} | {len(eps)} |")

        section = [
            f"## `{api_name}` — {title}",
            "",
            "| Method | Path | Summary | Query Params | Headers |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for method, path, meta in eps:
            summary = (meta.get("summary") or meta.get("description") or "—").replace("\n", " ").strip()
            if len(summary) > 80:
                summary = summary[:77] + "..."
            params = meta.get("parameters", [])
            q_params = format_params(params, "query")
            h_params = format_params(params, "header")
            section.append(f"| `{method}` | `{path}` | {summary} | {q_params} | {h_params} |")

        section.append("")
        api_sections.append("\n".join(section))

    lines.extend(["", "---", "", *api_sections])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH} ({len(lines)} lines across {len(api_sections)} APIs).")


if __name__ == "__main__":
    main()