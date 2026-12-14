#!/usr/bin/env python3
"""Execute Mock=Yes test cases from the Registered Nurses SVT Excel Test Harness."""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core_b2g.client import B2GClient


def find_default_xlsx() -> Path:
    filename = "Registered Nurses API-SVT Test Harness R12 - V3.xlsx"
    for folder in ("test_harness", "test_harnesses"):
        candidate = Path(folder) / filename
        if candidate.exists():
            return candidate
    return Path("test_harnesses") / filename


def parse_mock_params(raw: str | None) -> tuple[str | None, dict[str, str], dict[str, str | None]]:
    """Extract (uri_id, query_params, extra_headers) from 'Mock API Request Parameters'."""
    uri_id: str | None = None
    query: dict[str, str] = {}
    headers: dict[str, str | None] = {"X-Federated-Id": None}

    if not raw:
        return uri_id, query, headers

    in_headers = False
    for line in str(raw).splitlines():
        line = line.strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("request header"):
            in_headers = True
            continue
        if low.startswith("query params"):
            in_headers = False
            continue
        if "no request headers" in low:
            headers["X-Federated-Id"] = None
            continue

        # Handle "URI Params: id: 'Sub-...'"
        if low.startswith("uri params"):
            m = re.search(r"id\s*:\s*['\"]?([^'\"\s]+)", line, re.IGNORECASE)
            if m:
                uri_id = m.group(1).strip(" '\"")
            continue

        if ":" not in line:
            continue

        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip().strip(" '\"")

        if in_headers or k.lower().startswith("x-"):
            headers[k] = v
        elif k.lower() == "id":
            uri_id = v
        else:
            query[k] = v

    return uri_id, query, headers


def parse_method_and_path(steps: str, uri_id: str | None) -> tuple[str, str]:
    m = re.search(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/\S+)", steps, re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not parse method/path from Steps: {steps!r}")
    method = m.group(1).upper()
    path = m.group(2)
    if "{id}" in path:
        if not uri_id:
            raise ValueError(f"Path {path} requires an id, but none was parsed.")
        path = path.replace("{id}", uri_id)
    return method, path


def parse_expected_code(resp_cell: str | None) -> int:
    m = re.search(r"Status\s*:\s*(\d{3})", str(resp_cell or ""), re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not parse expected HTTP status from: {str(resp_cell)[:80]!r}")
    return int(m.group(1))


def redact_headers(hdrs: dict) -> dict:
    out = dict(hdrs)
    if "Authorization" in out:
        out["Authorization"] = "Bearer <REDACTED>"
    if "client_secret" in out:
        out["client_secret"] = "<REDACTED>"
    return out


def main() -> None:
    xlsx_path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_default_xlsx()
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb["APITest"]

    rows = list(ws.iter_rows(values_only=True))
    col_names = [str(c).strip() if c is not None else "" for c in rows[0]]
    idx = {name: i for i, name in enumerate(col_names)}

    client = B2GClient()
    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("call_logs") / f"registered_nurses_{run_ts}"
    log_dir.mkdir(parents=True, exist_ok=True)

    passed = 0
    failed = 0

    for row in rows[1:]:
        tc_id = row[idx["Testcase ID"]]
        mock_flag = str(row[idx["Available for test via Mock API"]] or "").strip().lower()
        if not tc_id or mock_flag != "yes":
            continue

        steps = str(row[idx["Steps"]] or "")
        uri_id, params, extra_headers = parse_mock_params(row[idx["Mock API Request Parameters"]])
        req_str = str(row[idx["Example Payload Request (Mock Request)"]] or "").strip()
        json_body = json.loads(req_str) if req_str.startswith(("{", "[")) else None        
        expected_code = parse_expected_code(row[idx["Example Payload Response (Mock Response)"]])

        method, path = parse_method_and_path(steps, uri_id)
        resp = client.request(
            method,
            "registered-nurses",
            path,
            params=params or None,
            json_body=json_body,
            extra_headers=extra_headers,
        )

        ok = resp.status_code == expected_code
        passed += int(ok)
        failed += int(not ok)
        status_tag = "PASS" if ok else "FAIL"
        print(f"[{status_tag}] {tc_id:6s} | {method:5s} {path:44s} | got {resp.status_code} (expected {expected_code})")

        try:
            resp_body = resp.json()
        except ValueError:
            resp_body = resp.text

        log_payload = {
            "testcase_id": tc_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "status": status_tag,
            "expected_http_code": expected_code,
            "actual_http_code": resp.status_code,
            "request": {
                "method": resp.request.method,
                "url": resp.request.url,
                "headers": redact_headers(dict(resp.request.headers)),
                "body": json_body,
            },
            "response": {
                "status_code": resp.status_code,
                "headers": dict(resp.headers),
                "body": resp_body,
            },
        }
        (log_dir / f"{tc_id}.json").write_text(json.dumps(log_payload, indent=2), encoding="utf-8")
        if os.getenv("B2G_SMOKE") == "1":
            break

    print(f"\nDone: {passed} passed, {failed} failed. Call logs saved to {log_dir}/")


if __name__ == "__main__":
    main()