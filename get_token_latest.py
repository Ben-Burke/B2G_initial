import os
import uuid
import requests
from dotenv import load_dotenv

load_dotenv()


def get_svt_token():
    auth_url = os.getenv("B2G_AUTH_URL")
    client_id = os.getenv("B2G_CLIENT_ID")
    client_secret = os.getenv("B2G_CLIENT_SECRET")
    scope = os.getenv("B2G_SCOPE")

    if not all([auth_url, client_id, client_secret]):
        print("[!] Missing B2G_AUTH_URL, B2G_CLIENT_ID, or B2G_CLIENT_SECRET in .env")
        return None

    correlation_id = str(uuid.uuid4())
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Correlation-Id": correlation_id,
	"client_id": client_id,
	"client_secret": client_secret,
    }
    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    if scope:
        payload["scope"] = scope

    print(f"[*] POSTing to: {auth_url}")
    print(f"[*] X-Correlation-Id: {correlation_id}")

    try:
        response = requests.post(auth_url, headers=headers, data=payload, timeout=15)
        print(f"[*] HTTP Status: {response.status_code}")

        if response.status_code in (200,201):
            data = response.json()
            token = data.get("access_token", "")
            expires_in = data.get("expires_in", "unknown")
            print(f"\n[+] SUCCESS! Token acquired (expires in {expires_in}s)")
            print(f"    Token preview: {token[:20]}...{token[-10:]}")
            return token
        else:
            print(f"\n[!] Request rejected:\n{response.text}")
            return None

    except requests.exceptions.RequestException as e:
        print(f"[!] Network/Connection Error: {e}")
        return None


if __name__ == "__main__":
    get_svt_token()
