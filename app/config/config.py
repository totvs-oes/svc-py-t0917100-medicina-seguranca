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
