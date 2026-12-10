import json
from core_b2g.client import B2GClient


def dump_response(label: str, resp) -> dict:
    print(f"\n=== {label} [{resp.status_code}] ===")
    try:
        data = resp.json()
    except ValueError:
        print(resp.text[:500])
        return {}

    if resp.status_code >= 400:
        print(json.dumps(data, indent=2))
        return data

    entries = data.get("entry", [])
    print(f"Total entries returned: {len(entries)}")
    for item in entries[:5]:
        res = item.get("resource", {})
        print(f"  - {res.get('resourceType')} | id={res.get('id')} | name={res.get('name', 'N/A')}")
    return data


def main() -> None:
    client = B2GClient()

    # 1. Tier 1: Organizations
    org_resp = client.get("provider", "/Organization", params={"_count": 10})
    org_data = dump_response("GET /Organization", org_resp)

    org_ids = [
        e["resource"]["id"]
        for e in org_data.get("entry", [])
        if "resource" in e and "id" in e["resource"]
    ]
    if not org_ids:
        print("\nNo Organization IDs returned; stopping top-down walk.")
        return

    first_org = org_ids[0]

    # 2. Tier 1: HealthcareServices for first Organization
    svc_resp = client.get("provider", "/HealthcareService", params={"organization": first_org, "_count": 10})
    svc_data = dump_response(f"GET /HealthcareService?organization={first_org}", svc_resp)

    svc_ids = [
        e["resource"]["id"]
        for e in svc_data.get("entry", [])
        if "resource" in e and "id" in e["resource"]
    ]

    # 3. Tier 2: Registered Nurse Attendance
    rn_params = {"organization": first_org, "_count": 10}
    if svc_ids:
        rn_params["service"] = svc_ids[0]
    rn_resp = client.get("registered-nurses", "/RegisteredNurseAttendance", params=rn_params)
    dump_response(f"GET /RegisteredNurseAttendance {rn_params}", rn_resp)


if __name__ == "__main__":
    main()