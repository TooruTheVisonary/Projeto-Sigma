import pymysql
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import auth, conteudo, jogos, perfil, redacao
from .config import API_DOCS, RAIZ
from .db import banco

app = FastAPI(title="SIGMA API", version="2.0.0", docs_url="/docs" if API_DOCS else None,
              redoc_url=None, openapi_url="/openapi.json" if API_DOCS else None)
for modulo in (auth, perfil, conteudo, jogos, redacao):
    app.include_router(modulo.router)


@app.middleware("http")
async def cabecalhos(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


_MSG = {"senha": "A senha precisa ter entre 8 e 128 caracteres.", "email": "Informe um e-mail válido.",
        "nome": "Informe seu nome.", "texto": "O texto da redação é obrigatório (até 20 mil caracteres).",
        "tema": "Informe o tema (até 300 caracteres).", "letra": "Letra inválida.", "valor": "Valor inválido."}


@app.exception_handler(RequestValidationError)
async def dados_invalidos(request: Request, exc: RequestValidationError):
    campo = next((str(p) for e in exc.errors() for p in e.get("loc", ()) if str(p) in _MSG), None)
    return JSONResponse(status_code=422, content={"detail": _MSG.get(campo, "Os dados enviados são inválidos.")})


@app.exception_handler(pymysql.err.MySQLError)
async def banco_indisponivel(request: Request, exc: pymysql.err.MySQLError):
    return JSONResponse(status_code=503, content={"detail": "O banco de dados está indisponível. Tente novamente em instantes."})


@app.get("/api/saude", tags=["infra"])
def saude():
    with banco() as cur:
        cur.execute("SELECT 1")
    return {"status": "ok"}



app.mount("/static", StaticFiles(directory=RAIZ / "static"), name="static")


@app.get("/", include_in_schema=False)
def interface():
    return FileResponse(RAIZ / "index.html", headers={"Cache-Control": "no-cache"})