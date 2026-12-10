#!/usr/bin/env python3
"""
Crawl specs/*/*-experience-api.json, resolve external relative $refs,
and generate a unified B2G endpoint & schema registry.
"""

import json
from pathlib import Path
from typing import Any

SPECS_DIR = Path("specs")
REGISTRY_OUT = Path("registry/b2g_registry.json")
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


class RefResolver:
    """Resolves internal (#/...) and relative file (file.json#/...) JSON pointers."""

    def __init__(self, root_file: Path):
        self.root_file = root_file.resolve()
        self.cache: dict[Path, Any] = {}

    def _load_file(self, path: Path) -> Any:
        resolved = path.resolve()
        if resolved not in self.cache:
            with resolved.open("r", encoding="utf-8") as f:
                self.cache[resolved] = json.load(f)
        return self.cache[resolved]

    def _follow_pointer(self, doc: Any, pointer: str) -> Any:
        if not pointer or pointer == "/":
            return doc
        parts = pointer.lstrip("/").split("/")
        curr = doc
        for part in parts:
            key = part.replace("~1", "/").replace("~0", "~")
            if isinstance(curr, list):
                curr = curr[int(key)]
            else:
                curr = curr[key]
        return curr

    def resolve(self, node: Any, current_file: Path, seen: set[str] | None = None) -> Any:
        if seen is None:
            seen = set()

        if isinstance(node, dict) and "$ref" in node and isinstance(node["$ref"], str):
            ref_str = node["$ref"]
            file_part, _, pointer_part = ref_str.partition("#")
            if file_part:
                base_dir = self.root_file.parent if file_part.startswith("/") else current_file.parent
                target_file = (base_dir / file_part.lstrip("/")).resolve()
            else:
                target_file = current_file.resolve()
            ref_key = f"{target_file}#{pointer_part}"

            if ref_key in seen:
                return {"$ref_cycle": ref_str}

            try:
                target_doc = self._load_file(target_file)
                target_node = self._follow_pointer(target_doc, pointer_part)
                return self.resolve(target_node, target_file, seen | {ref_key})
            except Exception as exc:
                return {"$ref_unresolved": ref_str, "error": str(exc)}

        return node


def extract_schema_summary(schema_obj: Any, resolver: RefResolver, current_file: Path) -> dict[str, Any]:
    if not isinstance(schema_obj, dict):
        return {}
    if "$ref" in schema_obj:
        return {"ref": schema_obj["$ref"]}
    resolved = resolver.resolve(schema_obj, current_file)
    if not isinstance(resolved, dict):
        return {}
    summary: dict[str, Any] = {}
    if "type" in resolved:
        summary["type"] = resolved["type"]
    if "properties" in resolved and isinstance(resolved["properties"], dict):
        summary["properties"] = list(resolved["properties"].keys())[:15]
    return summary


def parse_api_spec(spec_path: Path) -> dict[str, Any]:
    resolver = RefResolver(spec_path)
    doc = resolver._load_file(spec_path)

    info = doc.get("info", {})
    servers = [s.get("url", "") for s in doc.get("servers", [])]
    endpoints = []

    for path_str, path_item in doc.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue

        path_level_params = path_item.get("parameters", [])

        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue

            raw_params = path_level_params + operation.get("parameters", [])
            params_by_in: dict[str, list[dict[str, Any]]] = {"path": [], "query": [], "header": []}

            for p in raw_params:
                rp = resolver.resolve(p, spec_path)
                if not isinstance(rp, dict) or "name" not in rp:
                    continue
                loc = rp.get("in", "query")
                if loc in params_by_in:
                    params_by_in[loc].append({
                        "name": rp["name"],
                        "required": rp.get("required", False),
                        "type": rp.get("schema", {}).get("type", "string") if isinstance(rp.get("schema"), dict) else "string",
                    })

            # Success response schema (200 or 201)
            success_schema = {}
            responses = operation.get("responses", {})
            for code in ("200", "201"):
                if code in responses:
                    resp_obj = resolver.resolve(responses[code], spec_path)
                    content = resp_obj.get("content", {}) if isinstance(resp_obj, dict) else {}
                    json_media = content.get("application/json") or content.get("application/fhir+json") or next(iter(content.values()), {})
                    if isinstance(json_media, dict) and "schema" in json_media:
                        success_schema = {
                            "status": code,
                            **extract_schema_summary(json_media["schema"], resolver, spec_path),
                        }
                    break

            endpoints.append({
                "method": method.upper(),
                "path": path_str,
                "operation_id": operation.get("operationId", ""),
                "summary": operation.get("summary", "").strip(),
                "path_params": params_by_in["path"],
                "query_params": params_by_in["query"],
                "header_params": params_by_in["header"],
                "success_response": success_schema,
            })

    # Top-level schemas for data-model mapping
    schemas = list(doc.get("components", {}).get("schemas", {}).keys())

    return {
        "api_folder": spec_path.parent.name,
        "spec_file": str(spec_path),
        "title": info.get("title", ""),
        "version": info.get("version", ""),
        "servers": servers,
        "endpoint_count": len(endpoints),
        "endpoints": endpoints,
        "component_schemas": schemas,
    }


def main() -> None:
    spec_files = sorted(SPECS_DIR.glob("*/*-experience-api.json"))
    if not spec_files:
        raise SystemExit("No *-experience-api.json files found under specs/")

    registry = {"apis": []}

    for sf in spec_files:
        api_data = parse_api_spec(sf)
        registry["apis"].append(api_data)

    REGISTRY_OUT.parent.mkdir(parents=True, exist_ok=True)
    with REGISTRY_OUT.open("w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

    print(f"Wrote {REGISTRY_OUT} ({len(registry['apis'])} APIs)\n")
    for api in registry["apis"]:
        print(f"=== {api['api_folder']} ({api['title']} v{api['version']}) ===")
        for ep in api["endpoints"]:
            q_names = [q["name"] + ("*" if q["required"] else "") for q in ep["query_params"]]
            q_str = f" ?[{', '.join(q_names)}]" if q_names else ""
            print(f"  {ep['method']:6s} {ep['path']}{q_str}")
        if api["component_schemas"]:
            print(f"  Schemas ({len(api['component_schemas'])}): {', '.join(api['component_schemas'][:10])}"
                  + (" ..." if len(api["component_schemas"]) > 10 else ""))
        print()


if __name__ == "__main__":
    main()