import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _ler_env():
    arq = RAIZ / ".env"
    if not arq.exists():
        return
    for linha in arq.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


_ler_env()

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "sigma_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
COOKIE_SEGURO = os.getenv("COOKIE_SEGURO", "false").lower() == "true"
SESSAO_DIAS = int(os.getenv("SESSAO_DIAS", "14"))
API_DOCS = os.getenv("API_DOCS", "false").lower() == "true"
COOKIE_NOME = "sigma_sessao"
