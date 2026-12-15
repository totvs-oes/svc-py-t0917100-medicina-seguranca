import json
import logging
import unicodedata
from pathlib import Path

logger = logging.getLogger(__name__)

_DEAPARA_PATH = Path(__file__).parent.parent / "data" / "deapara.json"

def _carregar() -> dict:
    return json.loads(_DEAPARA_PATH.read_text(encoding="utf-8"))

_DEAPARA: dict = _carregar()
_EXAMES: dict = _DEAPARA.get("exames", _DEAPARA)
# índice secundário sem espaços para tolerar variações como "URINA TIPO1" vs "URINA TIPO 1"
_EXAMES_SEM_ESPACO: dict = {"".join(k.split()): v for k, v in _EXAMES.items()}


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.lower().strip()


def traduzir(laudo: dict) -> dict:
    """Preenche códigos Protheus e injeta COD_FORNECE/LJ_FORNECE/CNPJ_CONVENIO antes de 'resultado'."""
    # suporta tanto {"exames": [...]} quanto {"resultado": {"exames": [...]}}
    corpo = laudo.get("resultado", laudo)
    for exame in corpo.get("exames", []):
        chave_exame = " ".join(str(exame.get("codigo_exame_lab", "")).split()).upper()
        mapa_exame  = _EXAMES.get(chave_exame) or _EXAMES_SEM_ESPACO.get("".join(chave_exame.split()), {})

        exame["codigo_exame_lab_protheus"] = mapa_exame.get("codigo_protheus")

        if not mapa_exame:
            logger.warning("Exame sem mapeamento DE-PARA: '%s'", chave_exame)

        mapa_itens = mapa_exame.get("itens", {})

        for item in exame.get("resultados", []):
            chave_item = _normalizar(str(item.get("codigo_item_exame_lab", "")))
            mapa_item  = mapa_itens.get(chave_item, {})

            item["codigo_item_exame_lab_protheus"] = mapa_item.get("codigo_protheus")

            if not mapa_item:
                logger.warning(
                    "Item sem mapeamento DE-PARA: '%s' (exame: %s)",
                    chave_item, chave_exame,
                )

    # injeta metadados antes da chave "resultado"
    if "resultado" in laudo:
        resultado = laudo.pop("resultado")
        return {
            **{k: v for k, v in laudo.items()},
            "COD_FORNECE":   _DEAPARA.get("COD_FORNECE"),
            "LJ_FORNECE":    _DEAPARA.get("LJ_FORNECE"),
            "CNPJ_CONVENIO": _DEAPARA.get("CNPJ_CONVENIO"),
            "filial":        _DEAPARA.get("LJ_FORNECE"),
            "ID_LAUDO":      _DEAPARA.get("ID_LAUDO"),
            "resultado": resultado,
        }

    return laudo
