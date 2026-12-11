"""
Gera app/data/deapara.json a partir da planilha DE x PARA CMB.
Execute sempre que a planilha for atualizada:

    python app/scripts/gerar_deapara.py
"""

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


def formatar_codigo_item(valor) -> str | None:
    """Converte código numérico para string com zeros à esquerda (6 dígitos). Ex: 1 → '000001'."""
    if valor is None:
        return None
    try:
        return str(int(valor)).zfill(6)
    except (ValueError, TypeError):
        return str(valor).strip() or None


def gerar() -> None:
    wb = openpyxl.load_workbook(PLANILHA)
    ws = wb.active

    headers = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    idx = {h: i for i, h in enumerate(headers)}

    # lê metadados da primeira linha de dados (todos os registros têm os mesmos valores)
    primeira = next(ws.iter_rows(min_row=2, max_row=2, values_only=True))
    metadata = {
        "COD_FORNECE":    str(primeira[idx["COD_FORNECE"]]).zfill(6),
        "LJ_FORNECE":     str(primeira[idx["LJ_FORNECE"]]).zfill(2),
        "CNPJ_CONVENIO":  str(primeira[idx["CNPJ_CONVENIO"]]),
    }

    exames: dict = {}

    for row in ws.iter_rows(min_row=2, values_only=True):
        exame_lab      = row[idx["CODIGO_EXAME_LABORATORIO"]]
        exame_protheus = row[idx["CODIGO_EXAME_PROTHEUS"]]
        item_lab       = row[idx["CODIGO_EXAME_ITEM_LABORATORIO"]]
        item_protheus  = row[idx["CODIGO_EXAME_ITEM_PROTHEUS"]]

        if not exame_lab or not item_lab:
            continue

        chave_exame = " ".join(str(exame_lab).split()).upper()

        if chave_exame not in exames:
            exames[chave_exame] = {
                "codigo_protheus": str(exame_protheus).strip() if exame_protheus else None,
                "itens": {},
            }

        chave_item = normalizar(str(item_lab))
        exames[chave_exame]["itens"][chave_item] = {
            "codigo_protheus": formatar_codigo_item(item_protheus),
            "nome_original": str(item_lab).strip(),
        }

    deapara = {**metadata, "exames": exames}

    SAIDA.write_text(json.dumps(deapara, ensure_ascii=False, indent=2), encoding="utf-8")
    total_itens = sum(len(v["itens"]) for v in exames.values())
    print(f"Gerado: {SAIDA}")
    print(f"  {len(exames)} exames, {total_itens} itens")
    print(f"  COD_FORNECE={metadata['COD_FORNECE']}, LJ_FORNECE={metadata['LJ_FORNECE']}, CNPJ_CONVENIO={metadata['CNPJ_CONVENIO']}")


if __name__ == "__main__":
    gerar()
