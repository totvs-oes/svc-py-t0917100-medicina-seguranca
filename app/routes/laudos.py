import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.services.deapara_service import traduzir
from app.dependencies import validar_token

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/traduzir", dependencies=[Depends(validar_token)])
def traduzir_laudo(laudo: dict):
    """Recebe o JSON extraído pela API de leitura e preenche os códigos Protheus via DE-PARA."""
    try:
        return traduzir(laudo)
    except Exception as e:
        logger.exception("Falha ao traduzir laudo")
        return JSONResponse(
            status_code=422,
            content={"status": "falha", "erro": str(e)},
        )
