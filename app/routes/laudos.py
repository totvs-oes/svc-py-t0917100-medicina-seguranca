import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.services.sftp_service import buscar_proximo_pdf, mover_pdf
from app.services.leitor_pdf_service import extrair_laudo
from app.dependencies import validar_token

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/processar-proximo", dependencies=[Depends(validar_token)])
def processar_proximo():
    """Busca o próximo PDF no SFTP, extrai o laudo e move o arquivo"""

    resultado = buscar_proximo_pdf()

    if resultado is None:
        return JSONResponse(
            status_code=404,
            content={"status": "sem_arquivos", "mensagem": "Nenhum PDF na fila"}
        )

    nome, conteudo = resultado

    try:
        laudo = extrair_laudo(nome, conteudo)
        mover_pdf(nome, sucesso=True)
        logger.info("Arquivo %s processado com sucesso", nome)
        return {
            "status": "sucesso",
            "arquivo": nome,
            "laudo": laudo,
        }
    except Exception as e:
        logger.exception("Falha ao processar %s", nome)
        mover_pdf(nome, sucesso=False)
        return JSONResponse(
            status_code=422,
            content={
                "status": "falha",
                "arquivo": nome,
                "erro": str(e),
            }
        )