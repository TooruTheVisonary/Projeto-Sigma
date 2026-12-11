import hashlib
import secrets
import time
from collections import defaultdict, deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import HTTPException, Request, Response

from .config import COOKIE_NOME, COOKIE_SEGURO, SESSAO_DIAS
from .db import banco

ph = PasswordHasher()   
HASH_FALSO = ph.hash("senha-falsa-para-igualar-o-tempo")


def digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def criar_sessao(response: Response, cur, id_usuario: int):
    token = secrets.token_urlsafe(48)
    cur.execute(
        "INSERT INTO sigma_usuarios.sessoes (id_usuario, token_hash, expira_em) "
        "VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s DAY))",
        (id_usuario, digest(token), SESSAO_DIAS),
    )
    response.set_cookie(
        COOKIE_NOME, token, httponly=True, secure=COOKIE_SEGURO,
        samesite="lax", max_age=SESSAO_DIAS * 86400, path="/",
    )


def usuario_atual(request: Request) -> dict:
    
    token = request.cookies.get(COOKIE_NOME)
    if not token:
        raise HTTPException(401, "Entre na sua conta para continuar.")
    with banco() as cur:
        cur.execute(
            "SELECT u.id_usuario, u.nome, u.email "
            "FROM sigma_usuarios.sessoes s JOIN sigma_usuarios.usuarios u ON u.id_usuario = s.id_usuario "
            "WHERE s.token_hash = %s AND s.revogada_em IS NULL AND s.expira_em > NOW() AND u.ativo = 1",
            (digest(token),),
        )
        u = cur.fetchone()
    if not u:
        raise HTTPException(401, "Sua sessão expirou. Entre novamente.")
    return u


_JANELA_S, _MAX_FALHAS = 600, 5
_falhas: dict[str, deque] = defaultdict(deque)


def checar_limite(chave: str):
    agora, fila = time.time(), _falhas[chave]
    while fila and agora - fila[0] > _JANELA_S:
        fila.popleft()
    if len(fila) >= _MAX_FALHAS:
        raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos e tente de novo.")


def registrar_falha(chave: str):
    _falhas[chave].append(time.time())


def limpar_falhas(chave: str):
    _falhas.pop(chave, None)
