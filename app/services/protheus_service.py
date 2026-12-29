import httpx

from app.config.config import (
    PROTHEUS_PASSWORD,
    PROTHEUS_TENANTID,
    PROTHEUS_URL,
    PROTHEUS_USER,
)

_DEPARA = "/CMBDEPAR/api/v1/cmb/mdt/de-para-exames"
_LAUDOS = "/CMBDOCS/api/v1/cmb/mdt/laudos"
_RESULTADOS = "/CMBLAUDO/api/v1/cmb/mdt/resultados-exames"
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


def gravar_resultados(laudo: dict) -> dict:
    """Grava os exames; devolve a resposta do Protheus mesmo quando é erro HTTP."""
    with _cliente() as client:
        resposta = client.post(_RESULTADOS, json=laudo, timeout=120)

    try:
        dados = resposta.json()
    except ValueError:
        dados = None

    if not isinstance(dados, dict):
        dados = {"status": "erro", "mensagem": f"HTTP {resposta.status_code} sem JSON na resposta"}
    elif resposta.is_error:
        dados = {
            **dados,
            "status": "erro",
            "mensagem": dados.get("mensagem") or dados.get("errorMessage") or f"HTTP {resposta.status_code}",
        }
    return dados
