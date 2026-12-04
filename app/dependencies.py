from fastapi import Header, HTTPException
from app.config.config import TOKEN_API

def validar_token(authorization: str = Header(...)):
    if not TOKEN_API:
        raise RuntimeError("TOKEN_API não configurada.")
    if authorization != f"Bearer {TOKEN_API}":
        raise HTTPException(status_code=401, detail="Token inválido.")