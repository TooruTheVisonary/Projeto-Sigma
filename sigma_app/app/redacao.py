
import json

from fastapi import APIRouter, Depends, HTTPException

from .analise import analisar, contar_palavras
from .db import banco
from .regras import XP_REDACAO, avaliar_medalhas, dar_xp
from .schemas import AvaliacaoIn, RedacaoIn
from .seguranca import usuario_atual

router = APIRouter(prefix="/api/redacoes", tags=["redação"])
Q = "sigma_questoes."
_SELECT = (f"SELECT r.id_redacao, r.tema, r.texto, r.analise, r.criada_em, a.c1, a.c2, a.c3, a.c4, a.c5, a.comentario "
           f"FROM {Q}redacoes r LEFT JOIN {Q}redacao_avaliacoes a ON a.id_redacao = r.id_redacao ")


def _formatar(r):
    analise = r["analise"]
    if isinstance(analise, (str, bytes)):
        analise = json.loads(analise)
    avaliada = r["c1"] is not None
    return {"id": r["id_redacao"], "t": r["tema"], "x": r["texto"], "d": r["criada_em"].strftime("%d/%m/%Y"), "a": analise,
            "r": [r["c1"], r["c2"], r["c3"], r["c4"], r["c5"]] if avaliada else None,
            "n": (r["comentario"] or "") if avaliada else ""}


@router.get("")
def listar(u: dict = Depends(usuario_atual)):
    with banco() as cur:
        cur.execute(_SELECT + "WHERE r.id_usuario = %s ORDER BY r.criada_em DESC, r.id_redacao DESC", (u["id_usuario"],))
        return [_formatar(r) for r in cur.fetchall()]


@router.post("", status_code=201)
def salvar(d: RedacaoIn, u: dict = Depends(usuario_atual)):
    tema, texto = d.tema.strip(), d.texto.strip()
    if not tema or contar_palavras(texto) < 30:
        raise HTTPException(422, "Informe o tema e escreva ao menos 30 palavras.")
    analise = analisar(texto)
    uid = u["id_usuario"]
    with banco() as cur:
        cur.execute(f"INSERT INTO {Q}redacoes (id_usuario, tema, texto, palavras, analise) VALUES (%s, %s, %s, %s, %s)",
                    (uid, tema, texto, analise["w"], json.dumps(analise)))
        novo = cur.lastrowid
        dar_xp(cur, uid, XP_REDACAO)
        avaliar_medalhas(cur, uid)
        cur.execute(_SELECT + "WHERE r.id_redacao = %s", (novo,))
        return _formatar(cur.fetchone())


@router.put("/{id_redacao}/avaliacao")
def avaliar(id_redacao: int, d: AvaliacaoIn, u: dict = Depends(usuario_atual)):
    with banco() as cur:
        cur.execute(f"SELECT 1 FROM {Q}redacoes WHERE id_redacao = %s AND id_usuario = %s", (id_redacao, u["id_usuario"]))
        if not cur.fetchone():
            raise HTTPException(404, "Redação não encontrada.")
        cur.execute(f"INSERT INTO {Q}redacao_avaliacoes (id_redacao, c1, c2, c3, c4, c5, comentario) VALUES (%s, %s, %s, %s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE c1 = VALUES(c1), c2 = VALUES(c2), c3 = VALUES(c3), c4 = VALUES(c4), "
                    "c5 = VALUES(c5), comentario = VALUES(comentario)", (id_redacao, *d.c, d.comentario))
    return {"ok": True, "total": sum(d.c)}


@router.delete("/{id_redacao}")
def excluir(id_redacao: int, u: dict = Depends(usuario_atual)):
    with banco() as cur:
        cur.execute(f"DELETE FROM {Q}redacoes WHERE id_redacao = %s AND id_usuario = %s", (id_redacao, u["id_usuario"]))
        if not cur.rowcount:
            raise HTTPException(404, "Redação não encontrada.")
    return {"ok": True}
