#!/usr/bin/env python3
"""Execute Mock=Y test cases from the Client Management SVT Excel Test Harness."""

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
    filename = "Client Management API - SVT Test Harness R14.xlsx"
    for folder in ("test_harness", "test_harnesses"):
        candidate = Path(folder) / filename
        if candidate.exists():
            return candidate
    return Path("test_harnesses") / filename


def parse_headers(raw: str | None) -> dict[str, str | None]:
    headers: dict[str, str | None] = {"X-Federated-Id": None}
    if not raw or str(raw).strip().upper() == "N/A":
        return headers
    for line in str(raw).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        headers[k.strip()] = v.strip().strip(" '\"")
    return headers


def parse_query_list(raw: str | None) -> list[tuple[str, str]]:
    params: list[tuple[str, str]] = []
    if not raw or str(raw).strip().upper() == "N/A":
        return params
    for line in str(raw).splitlines():
        line = line.strip().rstrip("&").strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        params.append((k.strip().strip(" '\""), v.strip().strip(" '\"")))
    return params


def parse_uri_params(raw: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not raw or str(raw).strip().upper() == "N/A":
        return out
    for line in str(raw).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip().strip(" '\"")] = v.strip().strip(" '\"")
    return out


def parse_method_and_path(steps: str, uri_params: dict[str, str]) -> tuple[str, str]:
    m = re.search(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(?:\[base\])?(/\S+)", steps, re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not parse method/path from Steps: {steps!r}")
    method = m.group(1).upper()
    path = m.group(2)
    for k, v in uri_params.items():
        path = path.replace(f"{{{k}}}", v)
    return method, path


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

    steps_col = idx.get("Steps", idx.get("Steps*"))
    query_col = idx.get("API Request\nQuery Parameters", idx.get("API Request\nQuery Parameter"))

    client = B2GClient()
    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("call_logs") / f"clients_{run_ts}"
    log_dir.mkdir(parents=True, exist_ok=True)

    passed = 0
    failed = 0

    for row in rows[1:]:
        tc_id = str(row[idx["Testcase ID"]] or "").strip()
        mock_flag = str(row[idx["Mock data provided for API"]] or "").strip().upper()
        if not tc_id or mock_flag != "Y":
            continue

        steps = str(row[steps_col] or "")
        uri_params = parse_uri_params(row[idx["API Request\nURI Parameters"]])
        params = parse_query_list(row[query_col])
        extra_headers = parse_headers(row[idx["API \nRequest Header"]])
        expected_code = int(row[idx["Expected HTTP Response Code"]])
        if os.getenv("B2G_POSITIVE_ONLY") == "1" and expected_code >= 400:
            continue

        method, path = parse_method_and_path(steps, uri_params)
        resp = client.request(
            method,
            "clients",
            path,
            params=params or None,
            extra_headers=extra_headers,
        )

        ok = resp.status_code == expected_code
        passed += int(ok)
        failed += int(not ok)
        status_tag = "PASS" if ok else "FAIL"
        print(f"[{status_tag}] {tc_id:9s} | {method:5s} {path:30s} | got {resp.status_code} (expected {expected_code})")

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