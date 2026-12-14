import json
import os
import time
import uuid
from pathlib import Path
import requests
from core_b2g.config import B2GConfig, API_PREFIXES

TOKEN_CACHE_PATH = Path(".b2g_token_cache.json")


class TokenManager:
    def __init__(self, config: B2GConfig):
        self.config = config
        self._access_token: str | None = None
        self._expires_at: float = 0.0

    def _load_cached_token(self, now: float) -> str | None:
        if not TOKEN_CACHE_PATH.exists():
            return None
        try:
            cached = json.loads(TOKEN_CACHE_PATH.read_text(encoding="utf-8"))
            if (
                cached.get("client_id") == self.config.client_id
                and cached.get("access_token")
                and now < float(cached.get("expires_at", 0.0))
            ):
                self._access_token = cached["access_token"]
                self._expires_at = float(cached["expires_at"])
                return self._access_token
        except (ValueError, KeyError, OSError):
            return None
        return None

    def _save_cached_token(self) -> None:
        try:
            TOKEN_CACHE_PATH.write_text(
                json.dumps(
                    {
                        "client_id": self.config.client_id,
                        "access_token": self._access_token,
                        "expires_at": self._expires_at,
                    }
                ),
                encoding="utf-8",
            )
            os.chmod(TOKEN_CACHE_PATH, 0o600)
        except OSError:
            pass

    def get_token(self, force_refresh: bool = False) -> str:
        now = time.time()
        if not force_refresh:
            if self._access_token and now < self._expires_at:
                return self._access_token
            cached = self._load_cached_token(now)
            if cached:
                return cached

        auth_base = self.config.api_urls["authentication"]
        url = auth_base if auth_base.endswith("/access-tokens") else f"{auth_base}/oauth2/access-tokens"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }
        if self.config.scope:
            data["scope"] = self.config.scope

        cooldown = int(os.getenv("B2G_WAF_COOLDOWN", "65"))
        for attempt in range(2):
            headers = {
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
                "X-Correlation-Id": str(uuid.uuid4()),
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            resp = requests.post(url, headers=headers, data=data, timeout=30)
            if (
                resp.status_code == 403
                and "volt-adc" in resp.headers.get("server", "").lower()
                and attempt == 0
            ):
                print(f"  [WAF] volt-adc 403 on auth; waiting {cooldown}s for cooldown...", flush=True)
                time.sleep(cooldown)
                continue
            break

        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Auth failed ({resp.status_code}): {resp.text}")

        payload = resp.json()
        self._access_token = payload["access_token"]
        ttl = int(payload.get("expires_in", 299))
        self._expires_at = time.time() + max(ttl - 15, 10)
        self._save_cached_token()
        return self._access_token