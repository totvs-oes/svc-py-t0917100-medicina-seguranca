import ast
import base64
import binascii
import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, model_validator

from app.services.deapara_service import traduzir
from app.services.email_service import enviar_erros
from app.services.leitor_pdf_service import extrair_laudo
from app.services.mensagem_service import montar_mensagens
from app.services.protheus_service import buscar_laudo, enviar_mensagens, gravar_resultados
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


def _falha_processar(status_code: int, erro: str, id_laudo: str | None = None) -> JSONResponse:
    if id_laudo:
        _registrar_erros(montar_mensagens({"status": "falha", "ID_LAUDO": id_laudo, "erro": erro}))
    else:
        enviar_erros(None, [erro])
    return _falha(status_code, erro, id_laudo)


@router.post("/processar", dependencies=[Depends(validar_token)])
def processar_laudo(req: ProcessarRequest):
    """Extrai o laudo (PDF recebido em base64 ou buscado no Protheus) e preenche os códigos."""
    arquivo_base64, nome_arquivo = req.arquivo_base64, req.nome_arquivo

    if not arquivo_base64:
        if not req.id_laudo:
            return _falha_processar(400, "Informe arquivo_base64 ou id_laudo")
        try:
            registro = buscar_laudo(req.id_laudo)
        except Exception as e:
            logger.exception("Falha ao buscar o laudo %s no Protheus", req.id_laudo)
            return _falha_processar(502, str(e), req.id_laudo)
        if not registro:
            return _falha_processar(404, "Laudo não encontrado no Protheus", req.id_laudo)
        arquivo_base64 = registro.get("ZCP_PDF64") or ""
        nome_arquivo = nome_arquivo or registro.get("ZCP_NOME")

    nome_arquivo = nome_arquivo or "laudo.pdf"

    if arquivo_base64.startswith("data:"):
        arquivo_base64 = arquivo_base64.partition(",")[2]

    try:
        # o base64 pode chegar com quebras de linha
        conteudo = base64.b64decode("".join(arquivo_base64.split()), validate=True)
    except (binascii.Error, ValueError):
        return _falha_processar(400, "arquivo_base64 não é um base64 válido", req.id_laudo)

    if not conteudo.startswith(b"%PDF"):
        return _falha_processar(400, "O arquivo enviado não é um PDF", req.id_laudo)

    try:
        laudo = traduzir(extrair_laudo(nome_arquivo, conteudo))
    except Exception as e:
        logger.exception("Falha ao processar %s", nome_arquivo)
        return _falha_processar(502, str(e), req.id_laudo)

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


def _ler_resposta(corpo: dict) -> dict:
    dados = corpo
    while isinstance(dados, dict) and "data" in dados:
        dados = dados["data"]
        if isinstance(dados, str):
            try:
                dados = json.loads(dados)
            except ValueError:
                dados = ast.literal_eval(dados)
    if not isinstance(dados, dict):
        raise ValueError("O corpo não é um objeto")
    return dados


@router.post("/mensagens", dependencies=[Depends(validar_token)])
def gravar_mensagens(corpo: dict):
    """Recebe a resposta da gravação e registra no Protheus uma mensagem por erro."""
    try:
        resposta = _ler_resposta(corpo)
        mensagens = montar_mensagens(resposta)
    except (ValueError, SyntaxError) as e:
        return _falha(400, str(e))

    resumo = _registrar_erros(mensagens)
    if resumo["falhas"]:
        return JSONResponse(status_code=502, content={"status": "falha", **resumo})
    return {"status": "sucesso", **resumo}


def _registrar_erros(mensagens: list[dict]) -> dict:
    """Grava as mensagens no Protheus e envia o e-mail com todos os erros."""
    if not mensagens:
        return {"erros": 0, "gravadas": 0, "falhas": [], "email_enviado": False}

    try:
        falhas = enviar_mensagens(mensagens)
    except Exception as e:
        logger.exception("Falha ao gravar mensagens no Protheus")
        falhas = [str(e)] * len(mensagens)

    erros = [f"{m['mensagem']['titulo']} - {m['mensagem']['descricao']}" for m in mensagens]
    erros += [f"Mensagem não gravada no Protheus: {f}" for f in dict.fromkeys(falhas)]

    return {
        "erros": len(mensagens),
        "gravadas": len(mensagens) - len(falhas),
        "falhas": falhas,
        "email_enviado": enviar_erros(mensagens[0]["iddoc"], erros),
    }


@router.post("/gravar", dependencies=[Depends(validar_token)])
def gravar_laudo(corpo: dict):
    """Grava o laudo no Protheus e registra os erros; erro de gravação não derruba o fluxo."""
    try:
        laudo = _ler_resposta(corpo)
    except (ValueError, SyntaxError) as e:
        return _falha(400, str(e))

    id_laudo = laudo.get("ID_LAUDO")
    if not id_laudo or "resultado" not in laudo:
        enviar_erros(id_laudo, ["Gravação não executada: o corpo não traz ID_LAUDO e resultado"])
        return _falha(400, "Envie a resposta do /processar (com ID_LAUDO e resultado)", id_laudo)

    try:
        gravacao = gravar_resultados(laudo)
    except Exception as e:
        logger.exception("Falha ao gravar o laudo %s no Protheus", id_laudo)
        gravacao = {"status": "erro", "mensagem": f"Falha ao chamar a gravação: {e}"}

    mensagens = montar_mensagens({**gravacao, "id_laudo": id_laudo})
    return {"id_laudo": id_laudo, "gravacao": gravacao, **_registrar_erros(mensagens)}
