import os
from dataclasses import dataclass


@dataclass
class CustomerConfig:
    organization_name: str
    logo_url: str | None
    primary_color: str
    header_color: str
    wifi_ssid: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_from: str


def load_config() -> CustomerConfig:
    return CustomerConfig(
        organization_name=os.environ.get("ORGANIZATION_NAME", "Organisation"),
        logo_url=os.environ.get("LOGO_URL") or None,
        primary_color=os.environ.get("PRIMARY_COLOR", "#7A0CE8"),
        header_color=os.environ.get("HEADER_COLOR", "#4B0082"),
        wifi_ssid=os.environ.get("WIFI_SSID", ""),
        smtp_host=os.environ.get("SMTP_HOST", ""),
        smtp_port=int(os.environ.get("SMTP_PORT", "587")),
        smtp_user=os.environ.get("SMTP_USER", ""),
        smtp_password=os.environ.get("SMTP_PASSWORD", ""),
        smtp_from=os.environ.get("SMTP_FROM", ""),
    )


_config: CustomerConfig | None = None


def get_config() -> CustomerConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config
