import httpx

from app.config.config import (
    PROTHEUS_PASSWORD,
    PROTHEUS_TENANTID,
    PROTHEUS_URL,
    PROTHEUS_USER,
)

_DEPARA = "/CMBDEPAR/api/v1/cmb/mdt/de-para-exames"
_LAUDOS = "/CMBDOCS/api/v1/cmb/mdt/laudos"
_MENSAGENS = "/CMBMSG/api/v1/cmb/mdt/mensagens"


def _cliente() -> httpx.Client:
    if not (PROTHEUS_URL and PROTHEUS_USER and PROTHEUS_PASSWORD):
        raise RuntimeError("Configure PROTHEUS_URL, PROTHEUS_USER e PROTHEUS_PASSWORD no .env")

    return httpx.Client(
        base_url=PROTHEUS_URL,
        auth=(PROTHEUS_USER, PROTHEUS_PASSWORD),
        headers={"tenantid": PROTHEUS_TENANTID},
        timeout=60,
        verify=False,
    )


def _paginar(caminho: str):
    """Percorre todas as páginas de um endpoint do Protheus, item a item."""
    with _cliente() as client:
        pagina = 1
        while True:
            resposta = client.get(caminho, params={"page": pagina, "pageSize": 500})
            resposta.raise_for_status()
            dados = resposta.json()
            yield from dados.get("items", [])

            if pagina >= int(dados.get("totalPages") or 1):
                return
            pagina += 1


def buscar_depara() -> list[dict]:
    return list(_paginar(_DEPARA))


def buscar_laudo(id_laudo: str) -> dict | None:
    """Localiza o laudo pelo ZCP_IDDOC (o endpoint não filtra por documento)."""
    return next((i for i in _paginar(_LAUDOS) if i.get("ZCP_IDDOC") == id_laudo), None)


def enviar_mensagens(mensagens: list[dict]) -> list[str]:
    """Grava uma mensagem por vez; devolve as falhas sem interromper as demais."""
    falhas = []
    with _cliente() as client:
        for corpo in mensagens:
            try:
                client.post(_MENSAGENS, json=corpo).raise_for_status()
            except httpx.HTTPError as e:
                falhas.append(f"{corpo['mensagem']['titulo']}: {e}")
    return falhas
