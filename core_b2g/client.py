import os
import time
import uuid
from typing import Any
import requests
from core_b2g.config import B2GConfig
from core_b2g.auth import TokenManager


class B2GClient:
    def __init__(self, config: B2GConfig | None = None):
        self.config = config or B2GConfig.from_env()
        self.auth = TokenManager(self.config)
        self.session = requests.Session()

    def _headers(self, extra: dict[str, str | None] | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.auth.get_token()}",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "X-Correlation-Id": str(uuid.uuid4()),
            "Accept": "application/json",
        }
        if self.config.federated_id:
            headers["X-Federated-Id"] = self.config.federated_id
        if extra:
            for k, v in extra.items():
                if v is None:
                    headers.pop(k, None)
                else:
                    headers[k] = v
        return headers

    def request(
        self,
        method: str,
        api: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        extra_headers: dict[str, str | None] | None = None,
    ) -> requests.Response:
        api_base = self.config.api_urls[api]
        url = f"{api_base}/{path.lstrip('/')}"
        merged_extra: dict[str, str | None] = {}
        if json_body is not None:
            merged_extra["Content-Type"] = "application/json"
        if extra_headers:
            merged_extra.update(extra_headers)

        cooldown = int(os.getenv("B2G_WAF_COOLDOWN", "65"))
        for attempt in range(2):
            headers = self._headers(merged_extra or None)
            resp = self.session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                params=params,
                json=json_body,
                timeout=30,
            )
            if (
                resp.status_code == 403
                and "volt-adc" in resp.headers.get("server", "").lower()
                and attempt == 0
            ):
                print(f"  [WAF] volt-adc 403 on {path}; waiting {cooldown}s for cooldown...", flush=True)
                time.sleep(cooldown)
                continue
            break

        delay = float(os.getenv("B2G_REQUEST_DELAY", "0"))
        if delay > 0:
            time.sleep(delay)
        return resp

    def get(
        self,
        api: str,
        path: str,
        params: dict[str, Any] | None = None,
        extra_headers: dict[str, str | None] | None = None,
    ) -> requests.Response:
        return self.request("GET", api, path, params=params, extra_headers=extra_headers)

    def post(
        self,
        api: str,
        path: str,
        json_body: dict[str, Any],
        extra_headers: dict[str, str | None] | None = None,
    ) -> requests.Response:
        return self.request("POST", api, path, json_body=json_body, extra_headers=extra_headers)

    def patch(
        self,
        api: str,
        path: str,
        json_body: dict[str, Any],
        extra_headers: dict[str, str | None] | None = None,
    ) -> requests.Response:
        return self.request("PATCH", api, path, json_body=json_body, extra_headers=extra_headers)