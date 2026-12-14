import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://api-svt.health.gov.au"

API_PREFIXES = {
    "authentication": "/authentication/v2",
    "provider": "/providers/v2",
    "registered-nurses": "/registered-nurses/v3",
    "qi": "/quality-indicators/v2",
    "clients": "/clients/v1",
    "assessments": "/assessments/v1",
    "referrals": "/referrals/v1",
    "support-plans": "/support-plans/v1",
}


@dataclass(frozen=True)
class B2GConfig:
    client_id: str
    client_secret: str
    scope: str
    federated_id: str = ""
    api_urls: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "B2GConfig":
        base_url = os.getenv("B2G_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        client_id = os.getenv("B2G_CLIENT_ID", "")
        client_secret = os.getenv("B2G_CLIENT_SECRET", "")
        scope = os.getenv("B2G_SCOPE", "")
        federated_id = os.getenv("B2G_FEDERATED_ID", "")

        missing = [k for k, v in {
            "B2G_CLIENT_ID": client_id,
            "B2G_CLIENT_SECRET": client_secret,
            "B2G_FEDERATED_ID": federated_id,
        }.items() if not v]
        if missing:
            raise ValueError(f"Missing required .env variables: {', '.join(missing)}")

        api_urls = {k: f"{base_url}{v}" for k, v in API_PREFIXES.items()}

        if os.getenv("B2G_AUTH_URL"):
            api_urls["authentication"] = os.environ["B2G_AUTH_URL"].rstrip("/")
        if os.getenv("B2G_PROVIDER_URL"):
            api_urls["provider"] = os.environ["B2G_PROVIDER_URL"].rstrip("/")
        if os.getenv("B2G_RN_URL"):
            api_urls["registered-nurses"] = os.environ["B2G_RN_URL"].rstrip("/")
        if os.getenv("B2G_QI_URL"):
            api_urls["qi"] = os.environ["B2G_QI_URL"].rstrip("/")     
        if os.getenv("B2G_SUPPORT_PLANS_URL"):
            api_urls["support-plans"] = os.environ["B2G_SUPPORT_PLANS_URL"].rstrip("/")
        if os.getenv("B2G_REFERRALS_URL"):
            api_urls["referrals"] = os.environ["B2G_REFERRALS_URL"].rstrip("/")
        if os.getenv("B2G_ASSESSMENTS_URL"):
            api_urls["assessments"] = os.environ["B2G_ASSESSMENTS_URL"].rstrip("/")
        if os.getenv("B2G_CLIENTS_URL"):
            api_urls["clients"] = os.environ["B2G_CLIENTS_URL"].rstrip("/")
        

        return cls(
            client_id=client_id,
            client_secret=client_secret,
            scope=scope,
            federated_id=federated_id,
            api_urls=api_urls,
        )