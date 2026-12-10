import argparse
import base64
import json
from core_b2g.client import B2GClient
from core_b2g.config import API_PREFIXES


def parse_kv(items: list[str] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Expected key=value, got: {item}")
        k, v = item.split("=", 1)
        result[k.strip()] = v.strip()
    return result


def dump_response(label: str, resp, raw: bool = False) -> dict:
    print(f"\n=== {label} [{resp.status_code}] ===")
    try:
        data = resp.json()
    except ValueError:
        print(resp.text[:1000])
        return {}

    if raw or resp.status_code >= 400:
        print(json.dumps(data, indent=2))
        return data

    entries = data.get("entry", [])
    if entries:
        print(f"Total entries returned: {len(entries)}")
        for item in entries[:10]:
            res = item.get("resource", {})
            print(f"  - {res.get('resourceType')} | id={res.get('id')} | name={res.get('name', 'N/A')}")
    else:
        print(json.dumps(data, indent=2))
    return data


def cmd_token(client: B2GClient, _args) -> None:
    tok = client.auth.get_token(force_refresh=True)
    payload_b64 = tok.split(".")[1]
    payload_b64 += "=" * (-len(payload_b64) % 4)
    claims = json.loads(base64.urlsafe_b64decode(payload_b64))
    print(json.dumps({
        "scope": claims.get("scope"),
        "expires_in": claims.get("expires_in"),
        "x-doha:b2g": claims.get("x-doha:b2g"),
        "x-dohac:org_details": claims.get("x-dohac:org_details"),
    }, indent=2))


def cmd_get(client: B2GClient, args) -> None:
    params = parse_kv(args.param)
    resp = client.get(args.api, args.path, params=params or None)
    dump_response(f"GET {args.api} {args.path} {params or ''}".strip(), resp, raw=args.raw)


def cmd_walk(client: B2GClient, args) -> None:
    org_resp = client.get("provider", "/Organization", params={"_count": args.count})
    org_data = dump_response("GET /Organization", org_resp, raw=args.raw)

    org_ids = [
        e["resource"]["id"]
        for e in org_data.get("entry", [])
        if "resource" in e and "id" in e["resource"]
    ]
    if not org_ids:
        print("\nNo Organization IDs returned; stopping top-down walk.")
        return

    first_org = org_ids[0]
    svc_resp = client.get("provider", "/HealthcareService", params={"organization": first_org, "_count": args.count})
    svc_data = dump_response(f"GET /HealthcareService?organization={first_org}", svc_resp, raw=args.raw)

    svc_ids = [
        e["resource"]["id"]
        for e in svc_data.get("entry", [])
        if "resource" in e and "id" in e["resource"]
    ]

    rn_params = {"organization": first_org, "_count": args.count}
    if svc_ids:
        rn_params["service"] = svc_ids[0]
    rn_resp = client.get("registered-nurses", "/RegisteredNurseAttendance", params=rn_params)
    dump_response(f"GET /RegisteredNurseAttendance {rn_params}", rn_resp, raw=args.raw)


def main() -> None:
    parser = argparse.ArgumentParser(prog="core_b2g", description="SydneyTech CoreB2G Top-Down Query CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("token", help="Fetch and decode a fresh SVT OAuth2 token")

    p_get = sub.add_parser("get", help="Run a GET request against any B2G API")
    p_get.add_argument("api", choices=sorted(API_PREFIXES.keys()), help="Target API key")
    p_get.add_argument("path", help="Resource path (e.g. /Organization, /Patient)")
    p_get.add_argument("-p", "--param", action="append", help="Query param as key=value (repeatable)")
    p_get.add_argument("--raw", action="store_true", help="Print full JSON response")

    p_walk = sub.add_parser("walk", help="Run top-down Organization -> HealthcareService -> RN walk")
    p_walk.add_argument("--count", type=int, default=10, help="Page size (_count)")
    p_walk.add_argument("--raw", action="store_true", help="Print full JSON responses")

    args = parser.parse_args()
    client = B2GClient()

    if args.command == "token":
        cmd_token(client, args)
    elif args.command == "get":
        cmd_get(client, args)
    elif args.command == "walk":
        cmd_walk(client, args)


if __name__ == "__main__":
    main()