import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

_TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")


class EmailService:
    @staticmethod
    def send_guest_credentials(
        guest_name: str,
        email_address: str,
        password: str,
        config,
        strings: dict,
    ) -> None:
        subject = strings["email_subject"].format(
            organization_name=config.organization_name
        )

        # Render HTML body via Jinja2
        env = Environment(loader=FileSystemLoader(_TEMPLATE_DIR), autoescape=True)
        template = env.get_template("email_guest.html")
        html_body = template.render(
            subject=subject,
            guest_name=guest_name,
            password=password,
            config=config,
            s=strings,
        )

        # Plain-text fallback
        text_body = "\n".join([
            strings["email_greeting"].format(guest_name=guest_name),
            "",
            strings["email_body_intro"],
            "",
            f"{strings['email_label_network']}: {config.wifi_ssid}",
            f"{strings['email_label_password']}: {password}",
            "",
            f"{strings['email_connect_heading']}:",
            f"1. {strings['email_step_1']}",
            f"2. {strings['email_step_2'].format(ssid=config.wifi_ssid)}",
            f"3. {strings['email_step_3']}",
            "",
            strings["email_footer"],
        ])

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = config.smtp_from
        msg["To"] = email_address
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP(config.smtp_host, config.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(config.smtp_user, config.smtp_password)
            smtp.send_message(msg)
