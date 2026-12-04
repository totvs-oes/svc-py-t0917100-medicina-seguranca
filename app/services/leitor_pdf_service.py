import json
import logging
import httpx

from app.config.config import (
    LEITOR_PDF_URL,
    LEITOR_PDF_TOKEN,
    LEITOR_PDF_MODEL,
)

logger = logging.getLogger(__name__)

# carrega o schema uma vez ao subir a aplicação
def _carregar_schema() -> str:
    import importlib.resources
    caminho = importlib.resources.files("app.schemas").joinpath("laudo_laboratorial.json")
    return caminho.read_text(encoding="utf-8")

_SCHEMA = _carregar_schema()

_PROMPT = (
    "Você é um sistema de extração de laudos laboratoriais. "
    "Extraia todas as informações do laudo em formato JSON estruturado, "
    "seguindo exatamente o schema fornecido. "
    "Para exames sem sub-grupos nomeados, use a chave 'sem_definicao' dentro de 'resultados'."
)


def extrair_laudo(nome_arquivo: str, conteudo_pdf: bytes) -> dict:
    """Envia o PDF para o iben-leitor-pdf e retorna o JSON extraído."""
    if not LEITOR_PDF_URL:
        raise RuntimeError("LEITOR_PDF_URL não configurada.")
    if not LEITOR_PDF_TOKEN:
        raise RuntimeError("LEITOR_PDF_TOKEN não configurado.")

    headers = {"Authorization": f"Bearer {LEITOR_PDF_TOKEN}"}

    files = {
        "arquivo": (nome_arquivo, conteudo_pdf, "application/pdf"),
    }
    data = {
        "prompt":      _PROMPT,
        "model":       LEITOR_PDF_MODEL,
        "temperature": "0.0",
        "schema":      _SCHEMA,
    }

    logger.info("Enviando %s para extração.", nome_arquivo)

    with httpx.Client(timeout=120) as client:
        response = client.post(
            f"{LEITOR_PDF_URL}/api/v1/extracoes/",
            headers=headers,
            files=files,
            data=data,
        )

    if response.status_code != 200:
        logger.error(
            "Falha na extração de %s: status=%d, body=%s",
            nome_arquivo,
            response.status_code,
            response.text[:500],
        )
        raise RuntimeError(
            f"api de leitura retornou {response.status_code}: {response.text[:200]}"
        )

    corpo = response.json()
    logger.info("Extração concluída para %s", nome_arquivo)
    return corpo["resultado"]