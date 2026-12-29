import logging
import re
import unicodedata

from app.services.protheus_service import buscar_depara

logger = logging.getLogger(__name__)


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.lower().strip()


def _chave_exame(texto: str) -> str:
    # ignora espaços para tolerar "URINA TIPO1" vs "URINA TIPO 1"
    return "".join(_normalizar(texto).split())


def _montar_mapa(registros: list[dict]) -> dict:
    """Converte os registros do endpoint em {exame: {codigo_protheus, itens}}."""
    exames: dict = {}
    for r in registros:
        exame = exames.setdefault(
            _chave_exame(r["zco_exalab"]),
            {"codigo_protheus": r["zco_exaerp"].strip(), "itens": {}},
        )
        nome = _normalizar(r["zco_itelab"])
        codigo = {"codigo_protheus": r["zco_iteerp"].strip()}
        exame["itens"][nome] = codigo
        # "vpm (volume paquetario medio)" também atende por "vpm"
        exame["itens"].setdefault(re.sub(r"\s*\(.*?\)", "", nome), codigo)
    return exames


def _sufixo_unidade(unidade: str) -> str | None:
    unidade = unidade.replace("µ", "u").replace("μ", "u").replace(" ", "").lower()
    if unidade == "%":
        return "%"
    if unidade in ("/ul", "/mm3", "mm3"):
        return "mm3"
    return None


def _buscar_item(mapa_itens: dict, chave_item: str, unidade: str) -> dict:
    """O de-para separa o valor relativo e o absoluto no nome (ex: 'basofilos %' e 'basofilos mm3')."""
    if chave_item in mapa_itens:
        return mapa_itens[chave_item]

    sufixo = _sufixo_unidade(unidade)
    if not sufixo:
        return {}

    # o cadastro grafa 'eosinofilos mmm3'
    variantes = [sufixo, "mmm3"] if sufixo == "mm3" else [sufixo]
    for variante in variantes:
        if f"{chave_item} {variante}" in mapa_itens:
            return mapa_itens[f"{chave_item} {variante}"]
    return {}


def traduzir(laudo: dict) -> dict:
    """Preenche códigos Protheus e injeta COD_FORNECE/LJ_FORNECE/CNPJ_CONVENIO antes de 'resultado'."""
    # suporta tanto {"exames": [...]} quanto {"resultado": {"exames": [...]}}
    corpo = laudo.get("resultado", laudo)
    registros = buscar_depara()
    if not registros:
        raise RuntimeError("O de-para do Protheus não retornou registros")
    exames = _montar_mapa(registros)
    fornecedor = registros[0]

    for exame in corpo.get("exames", []):
        chave_exame = " ".join(str(exame.get("codigo_exame_lab", "")).split()).upper()
        mapa_exame  = exames.get(_chave_exame(chave_exame), {})

        exame["codigo_exame_lab_protheus"] = mapa_exame.get("codigo_protheus")

        if not mapa_exame:
            logger.warning("Exame sem mapeamento DE-PARA: '%s'", chave_exame)

        mapa_itens = mapa_exame.get("itens", {})

        for item in exame.get("resultados", []):
            chave_item = _normalizar(str(item.get("codigo_item_exame_lab", "")))
            mapa_item  = _buscar_item(mapa_itens, chave_item, str(item.get("unidade") or ""))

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
            "COD_FORNECE":   fornecedor.get("zco_fornec"),
            "LJ_FORNECE":    fornecedor.get("zco_loja"),
            "CNPJ_CONVENIO": fornecedor.get("zco_cnpjco"),
            "filial":        fornecedor.get("zco_loja"),
            "ID_LAUDO":      laudo.get("ID_LAUDO"),
            "resultado": resultado,
        }

    return laudo
