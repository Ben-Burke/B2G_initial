import json
import os
import uuid
import requests
from dotenv import load_dotenv

load_dotenv()

AUTH_URL = os.getenv("B2G_AUTH_URL")
CLIENT_ID = os.getenv("B2G_CLIENT_ID")
CLIENT_SECRET = os.getenv("B2G_CLIENT_SECRET")
SCOPE = os.getenv("B2G_SCOPE")


def get_token():
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Correlation-Id": str(uuid.uuid4()),
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": SCOPE,
    }
    resp = requests.post(AUTH_URL, headers=headers, data=payload, timeout=15)
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"Auth failed ({resp.status_code}): {resp.text}")
    return resp.json()["access_token"]


def call_api(name, url, token):
    if not url or url.startswith("PASTE_"):
        print(f"[-] Skipping {name}: URL not set in .env")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "X-Correlation-Id": str(uuid.uuid4()),
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    print(f"\n[*] Calling {name}: GET {url}")
    resp = requests.get(url, headers=headers, timeout=15)
    print(f"[*] HTTP Status: {resp.status_code}")
    try:
        print(json.dumps(resp.json(), indent=2)[:1500])
    except ValueError:
        print(resp.text[:1500])


if __name__ == "__main__":
    token = get_token()
    print("[+] Acquired enriched SVT Bearer token.")
    call_api("Provider Management", os.getenv("B2G_PROVIDER_URL"), token)
    call_api("Registered Nurses", os.getenv("B2G_RN_URL"), token)