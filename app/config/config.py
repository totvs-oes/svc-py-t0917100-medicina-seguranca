import os
from dotenv import load_dotenv

load_dotenv()

TOKEN_API = os.getenv("TOKEN_API", "").strip()

# API de leitura de PDF
LEITOR_PDF_URL   = os.getenv("LEITOR_PDF_URL", "").strip()
LEITOR_PDF_TOKEN = os.getenv("LEITOR_PDF_TOKEN", "").strip()
LEITOR_PDF_MODEL = os.getenv("LEITOR_PDF_MODEL", "gpt-4o").strip()

# REST do Protheus
PROTHEUS_URL      = os.getenv("PROTHEUS_URL", "").strip().rstrip("/")
PROTHEUS_USER     = os.getenv("PROTHEUS_USER", "").strip()
PROTHEUS_PASSWORD = os.getenv("PROTHEUS_PASSWORD", "").strip()
PROTHEUS_TENANTID = os.getenv("PROTHEUS_TENANTID", "01,01").strip()

# E-mail de erros
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
SMTP_PORT     = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER     = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").replace(" ", "")  # o Google exibe a senha de app com espaços
EMAIL_DESTINATARIOS = [e.strip() for e in os.getenv("EMAIL_DESTINATARIOS", "").split(",") if e.strip()]
