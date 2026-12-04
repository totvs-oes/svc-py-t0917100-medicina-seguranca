import logging
import posixpath
import paramiko

from app.config.config import (
    HOST_SFTP, PORTA_SFTP, USUARIO_SFTP, SENHA_SFTP,
    PASTA_ENTRADA, PASTA_PROCESSADOS, PASTA_FALHAS,
)

logger = logging.getLogger(__name__)

def _conectar() -> tuple[paramiko.SSHClient, paramiko.SFTPClient]:
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    ssh.connect(
        HOST_SFTP,
        port=PORTA_SFTP,
        username=USUARIO_SFTP,
        password=SENHA_SFTP,
        timeout=30,
    )

    return ssh, ssh.open_sftp()


def buscar_proximo_pdf() -> tuple[str, bytes] | None:
    """Retorna (nome_arquivo, conteudo_bytes) do PDF mais antigo da pasta de entrada. Retorna None se não tiver PDFs"""
    ssh, sftp = _conectar()

    try:
        attrs = sftp.listdir_attr(PASTA_ENTRADA)
        pdfs = [a for a in attrs if a.filename.lower().endswith(".pdf")]

        if not pdfs:
            logger.info("Nenhum PDF encontrado em %s", PASTA_ENTRADA)
            return None

        mais_antigo = min(pdfs, key=lambda a: a.st_atime or 0)
        nome = mais_antigo.filename
        caminho = posixpath.join(PASTA_ENTRADA, nome)

        with sftp.open(caminho, "rb") as f:
            conteudo = f.read()

        logger.info("PDF lido: %s (%d bytes).", nome, len(conteudo))
        return nome, conteudo
    finally:
        sftp.close()
        ssh.close()


def mover_pdf(nome_arquivo: str, sucesso: bool) -> None:
    """Move o PDF para /processados ou /falhas conforme o resultado"""
    pasta_destino = PASTA_PROCESSADOS if sucesso else PASTA_FALHAS
    ssh, sftp = _conectar()

    try:
        #garanto que a pasta de destino existe
        try:
            sftp.stat(pasta_destino)
        except IOError:
            sftp.mkdir(pasta_destino)

        origem = posixpath.join(PASTA_ENTRADA, nome_arquivo)
        destino = posixpath.join(pasta_destino, nome_arquivo)
        sftp.rename(origem, destino)
        status = "processados" if sucesso else "falhas"
        logger.info("Arquivo %s movido para %s", nome_arquivo, status)
    finally:
        sftp.close()
        ssh.close()