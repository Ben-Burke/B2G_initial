import time
import uuid
import jwt
import requests
import os
from dotenv import load_dotenv

load_dotenv()

def sledgehammer_path():
    host = "https://api.health.gov.au"
    
    # Paths based on search results for "acm:Authentication-API"
    paths = [
        "/acm/v1/oauth/token",
        "/acm/Authentication-API/v1/token",
        "/acm/Authentication-API/oauth/token",
        "/b2g/Authentication-API/v1/token",
        "/b2g/v1/oauth/token",
        "/oauth/token",
        "/auth/oauth/v2/token",
        "/auth/token"
    ]

    client_id = os.getenv("B2G_CLIENT_ID")
    key_path = os.getenv("B2G_PRIVATE_KEY_PATH")
    
    # Generate Payload
    now = int(time.time())
    with open(key_path, "rb") as f:
        private_key = f.read()

    payload = {
        "iss": client_id,
        "sub": client_id,
        "aud": host, 
        "exp": now + 300,
        "iat": now,
        "jti": str(uuid.uuid4()),
    }
    signed_jwt = jwt.encode(payload, private_key, algorithm="RS256")

    print(f"[-] Scanning paths on {host}...")

    for path in paths:
        url = host + path
        try:
            # We use a short timeout to scan fast
            response = requests.post(
                url, 
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": signed_jwt,
                    "client_id": client_id
                },
                timeout=5
            )
            
            # If it's NOT 404, we found the API (even if it's 400/401 error)
            if response.status_code != 404:
                print(f"\n[!!!] BINGO! Found active endpoint: {path}")
                print(f"      Status: {response.status_code}")
                print(f"      Response: {response.text[:100]}") 
                print(f"      -> UPDATE .ENV B2G_AUTH_URL='{url}'")
                return
            else:
                 print(f"[.] {path} -> 404")

        except Exception as e:
            print(f"[x] {path} -> Error: {e}")

if __name__ == "__main__":
    sledgehammer_path()
