import json
import unicodedata
from pathlib import Path

import openpyxl

PLANILHA = Path(__file__).parent.parent / "data" / "DE x PARA CMB - Versão_02.xlsx"
SAIDA    = Path(__file__).parent.parent / "data" / "deapara.json"


def normalizar(texto: str) -> str:
    """Lowercase + remove acentos + strip — mesma lógica usada na API de tradução."""
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.lower().strip()


def gerar() -> None:
    wb = openpyxl.load_workbook(PLANILHA)
    ws = wb.active

    headers = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    idx = {h: i for i, h in enumerate(headers)}

    deapara: dict = {}

    for row in ws.iter_rows(min_row=2, values_only=True):
        exame_lab      = row[idx["CODIGO_EXAME_LABORATORIO"]]
        exame_protheus = row[idx["CODIGO_EXAME_PROTHEUS"]]
        item_lab       = row[idx["CODIGO_EXAME_ITEM_LABORATORIO"]]
        item_protheus  = row[idx["CODIGO_EXAME_ITEM_PROTHEUS"]]

        if not exame_lab or not item_lab:
            continue

        chave_exame = str(exame_lab).strip().upper()

        if chave_exame not in deapara:
            deapara[chave_exame] = {
                "codigo_protheus": str(exame_protheus).strip() if exame_protheus else None,
                "itens": {},
            }

        chave_item = normalizar(str(item_lab))
        deapara[chave_exame]["itens"][chave_item] = {
            "codigo_protheus": item_protheus,
            "nome_original": str(item_lab).strip(),
        }

    SAIDA.write_text(json.dumps(deapara, ensure_ascii=False, indent=2), encoding="utf-8")
    total_itens = sum(len(v["itens"]) for v in deapara.values())
    print(f"Gerado: {SAIDA}")
    print(f"  {len(deapara)} exames, {total_itens} itens")


if __name__ == "__main__":
    gerar()
