import time
import uuid
import requests
from core_b2g.config import B2GConfig, API_PREFIXES


class TokenManager:
    def __init__(self, config: B2GConfig):
        self.config = config
        self._access_token: str | None = None
        self._expires_at: float = 0.0

    def get_token(self, force_refresh: bool = False) -> str:
        now = time.time()
        if not force_refresh and self._access_token and now < self._expires_at:
            return self._access_token

        auth_base = self.config.api_urls["authentication"]
        url = auth_base if auth_base.endswith("/access-tokens") else f"{auth_base}/oauth2/access-tokens"
        headers = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "X-Correlation-Id": str(uuid.uuid4()),
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = {
            "grant_type": "client_credentials",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }
        if self.config.scope:
            data["scope"] = self.config.scope

        resp = requests.post(url, headers=headers, data=data, timeout=30)
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Auth failed ({resp.status_code}): {resp.text}")

        payload = resp.json()
        self._access_token = payload["access_token"]
        ttl = int(payload.get("expires_in", 299))
        self._expires_at = now + max(ttl - 15, 10)
        return self._access_token