import os
import smtplib
from email.message import EmailMessage

SMTP_HOST: str = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT: str = os.getenv("SMTP_PORT", "1025")
APP_BASE_URL: str = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000")

EMAIL_SENDER: str = "noreply@pf-auth.local"
VERIFICATION_SUBJECT: str = "Verifica il tuo indirizzo email"
VERIFICATION_BODY: str = "Clicca sul link qui sotto per verificare il tuo indirizzo:\n\n{link}"


class EmailService:
    def send_verification_email(self, to: str, token: str) -> None:
        link: str = f"{APP_BASE_URL}/auth/verify-email?token={token}"
        message = EmailMessage()
        message["From"] = EMAIL_SENDER
        message["To"] = to
        message["Subject"] = VERIFICATION_SUBJECT
        message.set_content(VERIFICATION_BODY.format(link=link))
        with smtplib.SMTP(SMTP_HOST, int(SMTP_PORT)) as smtp:
            smtp.send_message(message)
