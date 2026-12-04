import os 
from dotenv import load_dotenv


load_dotenv()

# SFTP
HOST_SFTP      = os.getenv("HOST_SFTP", "").strip()
PORTA_SFTP     = int(os.getenv("PORTA_SFTP", "22"))
USUARIO_SFTP   = os.getenv("USUARIO_SFTP", "").strip()
SENHA_SFTP     = os.getenv("SENHA_SFTP", "").strip()

PASTA_ENTRADA      = os.getenv("PASTA_ENTRADA", "").strip()
PASTA_PROCESSADOS  = os.getenv("PASTA_PROCESSADOS", "").strip()
PASTA_FALHAS       = os.getenv("PASTA_FALHAS", "").strip()
TOKEN_API          = os.getenv("TOKEN_API", "").strip()

# API leitura
LEITOR_PDF_URL   = os.getenv("LEITOR_PDF_URL", "").strip()
LEITOR_PDF_TOKEN = os.getenv("LEITOR_PDF_TOKEN", "").strip()
LEITOR_PDF_MODEL = os.getenv("LEITOR_PDF_MODEL", "gpt-4o").strip()