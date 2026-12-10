import json
import logging
import unicodedata
from pathlib import Path

logger = logging.getLogger(__name__)

_DEAPARA_PATH = Path(__file__).parent.parent / "data" / "deapara.json"

def _carregar() -> dict:
    return json.loads(_DEAPARA_PATH.read_text(encoding="utf-8"))

_DEAPARA: dict = _carregar()


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.lower().strip()


def traduzir(laudo: dict) -> dict:
    """Preenche codigo_exame_lab_protheus e codigo_item_exame_lab_protheus via deapara.json."""
    # suporta tanto {"exames": [...]} quanto {"resultado": {"exames": [...]}}
    corpo = laudo.get("resultado", laudo)
    for exame in corpo.get("exames", []):
        chave_exame = str(exame.get("codigo_exame_lab", "")).strip().upper()
        mapa_exame  = _DEAPARA.get(chave_exame, {})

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

    return laudo
