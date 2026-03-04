"""Send job alert emails via Gmail SMTP."""

import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date
from pathlib import Path
from typing import List

from jinja2 import Template

from src.models import Job

logger = logging.getLogger(__name__)

TEMPLATE_PATH = Path(__file__).resolve().parent / "email_template.html"


def _render_email(watched_jobs: List[Job], other_jobs: List[Job], today: str) -> str:
    """Render the HTML email body using Jinja2 template."""
    template_str = TEMPLATE_PATH.read_text()
    template = Template(template_str)
    return template.render(
        watched_jobs=watched_jobs,
        other_jobs=other_jobs,
        today=today,
        total_count=len(watched_jobs) + len(other_jobs),
    )


def send(
    jobs: List[Job],
    sender: str,
    recipient: str,
    subject_prefix: str = "Daily Job Alert",
) -> bool:
    """
    Send a consolidated job alert email.

    Requires environment variables:
        GMAIL_ADDRESS: Gmail address (sender)
        GMAIL_APP_PASSWORD: Gmail App Password
    """
    gmail_address = os.environ.get("GMAIL_ADDRESS", sender)
    gmail_password = os.environ.get("GMAIL_APP_PASSWORD")

    if not gmail_password:
        logger.error("GMAIL_APP_PASSWORD not set, cannot send email")
        return False

    # Split jobs into watched vs other
    watched_jobs = [j for j in jobs if j.is_watched_company]
    other_jobs = [j for j in jobs if not j.is_watched_company]

    today = date.today().strftime("%Y-%m-%d")
    subject = f"{subject_prefix} - {today} ({len(jobs)} new jobs)"

    # Render HTML
    html_body = _render_email(watched_jobs, other_jobs, today)

    # Build email
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_address
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html"))

    # Send via Gmail SMTP
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_address, gmail_password)
            server.sendmail(gmail_address, recipient, msg.as_string())
        logger.info(f"Email sent to {recipient} with {len(jobs)} jobs")
        return True
    except smtplib.SMTPException as e:
        logger.error(f"Failed to send email: {e}")
        return False
