import logging
import smtplib
from email.message import EmailMessage

from app.config.config import EMAIL_DESTINATARIOS, SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER

logger = logging.getLogger(__name__)


def enviar_erros(id_laudo: str | None, erros: list[str]) -> bool:
    """Envia um e-mail com todos os erros do laudo. Nunca levanta exceção."""
    if not (SMTP_USER and SMTP_PASSWORD and EMAIL_DESTINATARIOS):
        logger.warning("E-mail não enviado: configure SMTP_USER, SMTP_PASSWORD e EMAIL_DESTINATARIOS")
        return False

    # só o ID do laudo e os erros: nada de dados do paciente
    email = EmailMessage()
    email["Subject"] = f"CMB - Erros no laudo {id_laudo or 'sem ID'}"
    email["From"] = SMTP_USER
    email["To"] = ", ".join(EMAIL_DESTINATARIOS)
    email.set_content(
        f"Laudo: {id_laudo or 'não informado'}\n\nErros:\n" + "\n".join(f"- {e}" for e in erros)
    )

    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as smtp:
            smtp.login(SMTP_USER, SMTP_PASSWORD)
            smtp.send_message(email)
    except (smtplib.SMTPException, OSError):
        logger.exception("Falha ao enviar o e-mail de erros do laudo %s", id_laudo)
        return False
    return True
