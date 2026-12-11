import pymysql
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .config import COOKIE_NOME, COOKIE_SEGURO
from .db import banco
from .schemas import LoginIn, RegistroIn
from .seguranca import (HASH_FALSO, InvalidHashError, VerificationError, VerifyMismatchError, checar_limite,
                        criar_sessao, digest, limpar_falhas, ph, registrar_falha, usuario_atual)

router = APIRouter(prefix="/api/auth", tags=["autenticação"])


@router.post("/registrar", status_code=201)
def registrar(d: RegistroIn):
    senha_hash = ph.hash(d.senha)
    try:
        with banco() as cur:
            cur.execute("INSERT INTO sigma_usuarios.usuarios (nome, email, senha_hash) VALUES (%s, %s, %s)",
                        (d.nome, d.email, senha_hash))
            cur.execute("INSERT INTO sigma_usuarios.configuracoes (id_usuario) VALUES (%s)", (cur.lastrowid,))
    except pymysql.err.IntegrityError as e:
        if e.args and e.args[0] == 1062:
            raise HTTPException(409, "Este e-mail já está cadastrado.")
        raise
    return {"ok": True}


@router.post("/entrar")
def entrar(d: LoginIn, request: Request, response: Response):
    chave = f"{request.client.host if request.client else '-'}|{d.email}"
    checar_limite(chave)
    with banco() as cur:
        cur.execute("SELECT id_usuario, nome, email, senha_hash FROM sigma_usuarios.usuarios "
                    "WHERE email = %s AND ativo = 1", (d.email,))
        u = cur.fetchone()
        ok = False
        try:
            ph.verify(u["senha_hash"] if u else HASH_FALSO, d.senha)
            ok = u is not None
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            ok = False
        if not ok:
            registrar_falha(chave)
            raise HTTPException(401, "E-mail ou senha incorretos.")
        limpar_falhas(chave)
        if ph.check_needs_rehash(u["senha_hash"]):
            cur.execute("UPDATE sigma_usuarios.usuarios SET senha_hash = %s WHERE id_usuario = %s",
                        (ph.hash(d.senha), u["id_usuario"]))
        criar_sessao(response, cur, u["id_usuario"])
    return {"usuario": {"nome": u["nome"], "email": u["email"]}}


@router.post("/sair")
def sair(request: Request, response: Response):
    token = request.cookies.get(COOKIE_NOME)
    if token:
        with banco() as cur:
            cur.execute("UPDATE sigma_usuarios.sessoes SET revogada_em = NOW() "
                        "WHERE token_hash = %s AND revogada_em IS NULL", (digest(token),))
    response.delete_cookie(COOKIE_NOME, path="/", httponly=True, secure=COOKIE_SEGURO, samesite="lax")
    return {"ok": True}


@router.get("/eu")
def eu(u: dict = Depends(usuario_atual)):
    return {"usuario": {"nome": u["nome"], "email": u["email"]}}
