def _mensagem(iddoc: str, tipo: str, titulo: str, descricao: str) -> dict:
    return {
        "iddoc": iddoc,
        "mensagem": {"tipo": tipo, "titulo": titulo, "descricao": descricao, "origem": "LYNN"},
        "statusDocumento": "E",
    }


def montar_mensagens(resposta: dict) -> list[dict]:
    """Gera uma mensagem por erro, a partir da resposta da gravação ou do /processar."""
    iddoc = resposta.get("id_laudo") or resposta.get("ID_LAUDO")
    if not iddoc:
        raise ValueError("A resposta não traz o id_laudo")

    # falha do /processar: {"status": "falha", "ID_LAUDO": ..., "erro": ...}
    if resposta.get("status") == "falha":
        return [_mensagem(iddoc, "ERRO_LEITURA", "Falha na leitura do laudo", str(resposta.get("erro")))]

    mensagens = [
        _mensagem(
            iddoc,
            "ERRO_GRAVACAO",
            f"Exame não gravado: {exame.get('codigo_exame_lab')}",
            exame.get("mensagem") or "Erro sem descrição",
        )
        for exame in resposta.get("exames") or []
        if exame.get("status") in ("erro", "parcial")
    ]

    # erro geral, sem detalhe por exame
    if not mensagens and resposta.get("status") == "erro":
        mensagens = [_mensagem(iddoc, "ERRO_GRAVACAO", "Laudo não gravado",
                               resposta.get("mensagem") or "Erro sem descrição")]

    return mensagens
