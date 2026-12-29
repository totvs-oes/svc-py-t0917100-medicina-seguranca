import logging
from pathlib import Path

import httpx

from app.config.config import LEITOR_PDF_URL, LEITOR_PDF_TOKEN, LEITOR_PDF_MODEL

logger = logging.getLogger(__name__)

_SCHEMA = (Path(__file__).parent.parent / "schemas" / "laudo_laboratorial.json").read_text(encoding="utf-8")

_PROMPT = (
    "Você é um sistema de extração de laudos laboratoriais. "
    "Extraia todas as informações do laudo em formato JSON estruturado, "
    "seguindo exatamente o schema fornecido. "
    "Para itens sem grupo nomeado, preencha 'descri_01' com 'sem_definicao'."
)


def extrair_laudo(nome_arquivo: str, conteudo_pdf: bytes) -> dict:
    """Envia o PDF para o extrator e retorna a resposta completa (metadados + 'resultado')."""
    if not LEITOR_PDF_URL:
        raise RuntimeError("LEITOR_PDF_URL não configurada.")
    if not LEITOR_PDF_TOKEN:
        raise RuntimeError("LEITOR_PDF_TOKEN não configurado.")

    logger.info("Enviando %s para extração.", nome_arquivo)

    with httpx.Client(timeout=120, verify=False) as client:
        response = client.post(
            f"{LEITOR_PDF_URL}/api/v1/extracoes/",
            headers={"Authorization": f"Bearer {LEITOR_PDF_TOKEN}"},
            files={"arquivo": (nome_arquivo, conteudo_pdf, "application/pdf")},
            data={
                "prompt": _PROMPT,
                "model": LEITOR_PDF_MODEL,
                "temperature": "0.0",
                "schema": _SCHEMA,
                "paginas_ocr_forcado": "-1",
            },
        )

    if response.status_code != 200:
        logger.error("Falha na extração de %s: status=%d", nome_arquivo, response.status_code)
        raise RuntimeError(
            f"API de leitura retornou {response.status_code}: {response.text[:200]}"
        )

    return response.json()
