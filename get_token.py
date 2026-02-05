import time
import uuid
import jwt  # pip install pyjwt
import requests
import os
from dotenv import load_dotenv

# Load config
load_dotenv()

def get_access_token():
    # 1. Config Check
    auth_url = os.getenv("B2G_AUTH_URL")
    client_id = os.getenv("B2G_CLIENT_ID")
    key_path = os.getenv("B2G_PRIVATE_KEY_PATH")
    software_id = os.getenv("B2G_SOFTWARE_ID")

    if not all([auth_url, client_id, key_path]):
        print("[!] FATAL: Missing variables in .env")
        return

    # 2. Sign JWT
    now = int(time.time())
    payload = {
        "iss": client_id,
        "sub": client_id,
        "aud": auth_url,
        "exp": now + 300,
        "iat": now,
        "jti": str(uuid.uuid4()),
    }

    try:
        with open(key_path, "rb") as f:
            private_key = f.read()
        signed_jwt = jwt.encode(payload, private_key, algorithm="RS256")
    except Exception as e:
        print(f"[!] Key Error: {e}")
        return

    # 3. Exchange for Token
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        # SVT often requires this header to prove you are using the test harness
        "Software-ID": software_id 
    }
    
    data = {
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": signed_jwt,
        "client_id": client_id
    }

    print(f"[*] POSTing to: {auth_url}")
    
    try:
        response = requests.post(auth_url, headers=headers, data=data)
        
        # 4. Handle Response (Debug Mode)
        if response.status_code == 200:
            token = response.json().get("access_token")
            print(f"\n[+] SUCCESS! Token received.")
            print(f"    Token: {token[:15]}...[truncated]")
            return token
        else:
            print(f"\n[!] REQUEST FAILED: {response.status_code}")
            print(f"    Raw Response: {response.text}") # <--- This is what we need to see!
            return None

    except Exception as e:
        print(f"[!] Network/Connection Error: {e}")

if __name__ == "__main__":
    get_access_token()
