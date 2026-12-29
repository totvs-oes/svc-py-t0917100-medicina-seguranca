import base64
import binascii
import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, model_validator

from app.services.deapara_service import traduzir
from app.services.leitor_pdf_service import extrair_laudo
from app.services.protheus_service import buscar_laudo
from app.dependencies import validar_token

logger = logging.getLogger(__name__)
router = APIRouter()


class ProcessarRequest(BaseModel):
    arquivo_base64: str | None = None
    nome_arquivo: str | None = None
    id_laudo: str | None = None

    @model_validator(mode="before")
    @classmethod
    def desembrulhar(cls, corpo):
        if not isinstance(corpo, dict):
            return corpo

        logger.info("Campos recebidos: %s", {k: len(str(v)) for k, v in corpo.items()})

        dados = corpo.get("data")
        if isinstance(dados, str):
            try:
                dados = json.loads(dados)
            except ValueError:
                return corpo
        return dados if isinstance(dados, dict) else corpo


def _falha(status_code: int, erro: str, id_laudo: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"status": "falha", "ID_LAUDO": id_laudo, "erro": erro},
    )


@router.post("/processar", dependencies=[Depends(validar_token)])
def processar_laudo(req: ProcessarRequest):
    """Extrai o laudo (PDF recebido em base64 ou buscado no Protheus) e preenche os códigos."""
    arquivo_base64, nome_arquivo = req.arquivo_base64, req.nome_arquivo

    if not arquivo_base64:
        if not req.id_laudo:
            return _falha(400, "Informe arquivo_base64 ou id_laudo")
        try:
            registro = buscar_laudo(req.id_laudo)
        except Exception as e:
            logger.exception("Falha ao buscar o laudo %s no Protheus", req.id_laudo)
            return _falha(502, str(e), req.id_laudo)
        if not registro:
            return _falha(404, "Laudo não encontrado no Protheus", req.id_laudo)
        arquivo_base64 = registro.get("ZCP_PDF64") or ""
        nome_arquivo = nome_arquivo or registro.get("ZCP_NOME")

    nome_arquivo = nome_arquivo or "laudo.pdf"

    if arquivo_base64.startswith("data:"):
        arquivo_base64 = arquivo_base64.partition(",")[2]

    try:
        # o base64 pode chegar com quebras de linha
        conteudo = base64.b64decode("".join(arquivo_base64.split()), validate=True)
    except (binascii.Error, ValueError):
        return _falha(400, "arquivo_base64 não é um base64 válido", req.id_laudo)

    if not conteudo.startswith(b"%PDF"):
        return _falha(400, "O arquivo enviado não é um PDF", req.id_laudo)

    try:
        laudo = traduzir(extrair_laudo(nome_arquivo, conteudo))
    except Exception as e:
        logger.exception("Falha ao processar %s", nome_arquivo)
        return _falha(502, str(e), req.id_laudo)

    laudo["ID_LAUDO"] = req.id_laudo
    return laudo


@router.post("/traduzir", dependencies=[Depends(validar_token)])
def traduzir_laudo(laudo: dict):
    """Recebe o JSON extraído pela API de leitura e preenche os códigos Protheus via DE-PARA."""
    try:
        return traduzir(laudo)
    except Exception as e:
        logger.exception("Falha ao traduzir laudo")
        return _falha(422, str(e))
