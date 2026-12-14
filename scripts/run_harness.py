#!/usr/bin/env python3
"""Execute Mock=Y test cases from a B2G SVT Excel Test Harness and save conformance call logs."""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
import openpyxl
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core_b2g.client import B2GClient


def parse_headers(raw: str | None) -> dict[str, str | None]:
    """Parse header lines from the Excel cell. Strips X-Federated-Id if not explicitly listed."""
    headers: dict[str, str | None] = {"X-Federated-Id": None}
    if not raw:
        return headers
    for line in str(raw).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        headers[k.strip()] = v.strip()
    return headers


def parse_query(raw: str | None) -> dict[str, str]:
    params: dict[str, str] = {}
    if not raw:
        return params
    for line in str(raw).splitlines():
        line = line.strip().rstrip("&").strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        params[k.strip()] = v.strip()
    return params


def parse_uri_id(raw: str | None) -> str | None:
    if not raw:
        return None
    m = re.search(r"id['\"]?\s*:\s*['\"]?([^'\"\s]+)", str(raw))
    return m.group(1) if m else None


def resolve_endpoint(steps: str, uri_id: str | None) -> tuple[str, str]:
    s = steps.lower()
    if "healthcareservice" in s:
        base = "/HealthcareService"
    elif "organization" in s:
        base = "/Organization"
    else:
        raise ValueError(f"Unrecognised resource in Steps: {steps!r}")
    return ("GET", f"{base}/{uri_id}" if uri_id else base)


def redact_headers(hdrs: dict) -> dict:
    """Keep call logs safe to share while preserving full header visibility."""
    out = dict(hdrs)
    if "Authorization" in out:
        out["Authorization"] = "Bearer <REDACTED>"
    if "client_secret" in out:
        out["client_secret"] = "<REDACTED>"
    return out


def main() -> None:
    xlsx_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("test_harnesses/Provider Management API - SVT Test Harness.xlsx")
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb["APITest"]

    rows = list(ws.iter_rows(values_only=True))
    col_names = [str(c).strip() if c is not None else "" for c in rows[0]]
    idx = {name: i for i, name in enumerate(col_names)}

    client = B2GClient()
    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("call_logs") / f"provider_{run_ts}"
    log_dir.mkdir(parents=True, exist_ok=True)

    passed = 0
    failed = 0

    for row in rows[1:]:
        tc_id = row[idx["Testcase ID"]]
        mock_flag = str(row[idx["Mock data provided for API"]] or "").strip().upper()
        if not tc_id or mock_flag != "Y":
            continue

        steps = str(row[idx["Steps"]] or "")
        uri_id = parse_uri_id(row[idx["API Request URI Parameters"]])
        params = parse_query(row[idx["API Request Query Parameters"]])
        extra_headers = parse_headers(row[idx["API \nRequest Header"]])
        expected_code = int(row[idx["Expected HTTP\nResponse Code"]])
        if os.getenv("B2G_POSITIVE_ONLY") == "1" and expected_code >= 400:
            continue

        method, path = resolve_endpoint(steps, uri_id)
        resp = client.request(method, "provider", path, params=params or None, extra_headers=extra_headers)

        ok = resp.status_code == expected_code
        passed += int(ok)
        failed += int(not ok)
        status_tag = "PASS" if ok else "FAIL"
        print(f"[{status_tag}] {tc_id:8s} | {method} {path:34s} | got {resp.status_code} (expected {expected_code})")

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