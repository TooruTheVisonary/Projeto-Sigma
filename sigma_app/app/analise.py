"""Pré-análise automática de estrutura da redação (não corrige ortografia nem argumentos e não dá nota)."""
import re

CONECTIVOS = ["além disso", "portanto", "contudo", "entretanto", "porém", "dessa forma", "assim", "logo", "pois",
              "ademais", "por conseguinte", "nesse sentido", "em suma", "todavia", "outrossim", "visto que",
              "embora", "por isso", "consequentemente", "com efeito", "ou seja", "sobretudo"]
_PALAVRAS = re.compile(r"[a-zà-ú]+")
_PROPOSTA = [
    re.compile(r"governo|ministério|estado|escola|mídia|ong|família|poder público|congresso|sociedade"),  # agente
    re.compile(r"deve|devem|cabe|criar|promover|implementar|ampliar|investir|garantir|fiscalizar"),        # ação
    re.compile(r"por meio|mediante|através|por intermédio"),                                              # meio
    re.compile(r"a fim de|com o objetivo|para que|com o intuito|visando|de modo a"),                      # finalidade
    re.compile(r"ou seja|isto é|por exemplo|como"),                                                       # detalhamento
]
_REPERTORIO = re.compile(r"segundo|de acordo com|conforme|filósofo|sociólogo|constituição|lei|ibge|pesquisa|dados|estudo")


def contar_palavras(texto: str) -> int:
    return len(re.findall(r"\S+", texto))


def analisar(texto: str) -> dict:
    t = texto.strip()
    baixo = t.lower()
    palavras = _PALAVRAS.findall(baixo)
    paragrafos = [p for p in t.split("\n") if p.strip()]
    frases = [f for f in re.split(r"[.!?]+", t) if f.strip()]
    freq: dict[str, int] = {}
    for p in palavras:
        if len(p) > 5:
            freq[p] = freq.get(p, 0) + 1
    ultimo = (paragrafos[-1] if paragrafos else "").lower()
    return {
        "w": len(palavras),
        "p": len(paragrafos),
        "cn": sum(1 for c in CONECTIVOS if c in baixo),
        "rep": [p for p, n in freq.items() if n >= 4],
        "pI": sum(1 for r in _PROPOSTA if r.search(ultimo)),
        "rpt": bool(_REPERTORIO.search(baixo)),
        "lg": sum(1 for f in frases if len(re.findall(r"[a-zà-ú]+", f, re.I)) > 40),
    }
