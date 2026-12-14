#!/usr/bin/env python3
"""Execute Mock test cases from the Quality Indicators SVT Excel Test Harness."""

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
    filename = "Quality Indicators API-SVT Test Harness.xlsx"
    for folder in ("test_harnesses", "test_harness"):
        candidate = Path(folder) / filename
        if candidate.exists():
            return candidate
    return Path("test_harnesses") / filename


def parse_headers(raw: str | None) -> dict[str, str | None]:
    headers: dict[str, str | None] = {"X-Federated-Id": None}
    if not raw:
        return headers
    for line in str(raw).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        headers[k.strip()] = v.strip().strip(" '\"")
    return headers


def parse_kv(raw: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not raw:
        return out
    for line in str(raw).splitlines():
        line = line.strip().rstrip("&").strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip().strip(" '\"")] = v.strip().strip(" '\"")
    return out


def parse_method_and_path(steps: str, uri_params: dict[str, str]) -> tuple[str, str]:
    m = re.search(r"\b(GET|POST|PUT|PATCH|DELETE)\s*(/\S+)", steps, re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not parse method/path from Steps: {steps!r}")
    method = m.group(1).upper()
    path = m.group(2)
    for k, v in uri_params.items():
        path = path.replace(f"{{{k}}}", v)
    return method, path


def load_payload_from_tab(wb: openpyxl.Workbook, cell_val: str | None):
    if not cell_val:
        return None
    s = str(cell_val).strip()
    m = re.search(r'"([^"]+)"', s)
    if m and m.group(1) in wb.sheetnames:
        ws = wb[m.group(1)]
        lines = []
        for row in ws.iter_rows(values_only=True):
            vals = [
                str(c).replace("\xa0", " ")
                for c in row
                if c is not None and str(c).replace("\xa0", " ").strip() != ""
            ]
            if vals:
                lines.append(" ".join(vals))
        return json.loads("\n".join(lines))
    if s.startswith(("{", "[")):
        return json.loads(s.replace("\xa0", " "))
    return None


def resolve_qi_api_key(client: B2GClient) -> str:
    for key in ("qi", "quality-indicators", "quality_indicators"):
        if key in client.config.api_urls:
            return key
    raise KeyError(
        f"No QI API URL configured in client.config.api_urls (found: {list(client.config.api_urls)}). "
        "Add 'qi': 'https://api-svt.health.gov.au/quality-indicators/v2' to config/env."
    )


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
    api_key = resolve_qi_api_key(client)

    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("call_logs") / f"qi_{run_ts}"
    log_dir.mkdir(parents=True, exist_ok=True)

    passed = 0
    failed = 0

    for row in rows[1:]:
        tc_id = row[idx["Testcase ID"]]
        avail = str(row[idx["Available for test via API"]] or "").strip().lower()
        if not tc_id or avail != "yes":
            continue

        steps = str(row[idx["Steps"]] or "")
        uri_params = parse_kv(row[idx["API Request\nURI Parameters"]])
        params = parse_kv(row[idx["API Request\nQuery Parameters"]])
        extra_headers = parse_headers(row[idx["API \nRequest Header"]])
        json_body = load_payload_from_tab(wb, row[idx["API Request Payload"]])
        expected_code = int(row[idx["Expected HTTP Response Code"]])
        if os.getenv("B2G_POSITIVE_ONLY") == "1" and expected_code >= 400:
            continue

        method, path = parse_method_and_path(steps, uri_params)
        resp = client.request(
            method,
            api_key,
            path,
            params=params or None,
            json_body=json_body,
            extra_headers=extra_headers,
        )

        ok = resp.status_code == expected_code
        passed += int(ok)
        failed += int(not ok)
        status_tag = "PASS" if ok else "FAIL"
        print(f"[{status_tag}] {tc_id:6s} | {method:5s} {path:40s} | got {resp.status_code} (expected {expected_code})")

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