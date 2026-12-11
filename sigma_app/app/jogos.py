import random

from fastapi import APIRouter, Depends, HTTPException

from .db import banco
from .geradores import nova_equacao
from .regras import avaliar_medalhas, dar_xp
from .schemas import LetraIn, ValorIn
from .seguranca import usuario_atual

router = APIRouter(prefix="/api/jogos", tags=["jogos"])
J = "sigma_jogos."
TOLERANCIA_S = 3  


def _jogo(cur, codigo):
    cur.execute(f"SELECT id_jogo, xp_por_vitoria, xp_por_acerto, erros_max, tempo_limite_s FROM {J}jogos WHERE codigo = %s", (codigo,))
    j = cur.fetchone()
    if not j:
        raise HTTPException(404, "Jogo não encontrado.")
    return j


@router.post("/forca/iniciar")
def forca_iniciar(u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        j = _jogo(cur, "forca")
        cur.execute(f"UPDATE {J}partidas SET status = 'abandonada' WHERE id_usuario = %s AND id_jogo = %s AND status = 'andamento'",
                    (uid, j["id_jogo"]))
        cur.execute(f"SELECT id_palavra, palavra, dica FROM {J}forca_palavras WHERE ativo = 1")
        palavras = cur.fetchall()
        if not palavras:
            raise HTTPException(503, "O banco de palavras da Forca está vazio.")
        p = random.choice(palavras)
        cur.execute(f"INSERT INTO {J}partidas (id_usuario, id_jogo, id_palavra) VALUES (%s, %s, %s)", (uid, j["id_jogo"], p["id_palavra"]))
        return {"id_partida": cur.lastrowid, "tamanho": len(p["palavra"]), "dica": p["dica"], "erros_max": j["erros_max"]}


@router.post("/forca/{id_partida}/letra")
def forca_letra(id_partida: int, d: LetraIn, u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        cur.execute(f"SELECT p.status, w.palavra, j.erros_max, j.xp_por_vitoria FROM {J}partidas p "
                    f"JOIN {J}jogos j ON j.id_jogo = p.id_jogo JOIN {J}forca_palavras w ON w.id_palavra = p.id_palavra "
                    "WHERE p.id_partida = %s AND p.id_usuario = %s AND j.codigo = 'forca' FOR UPDATE", (id_partida, uid))
        p = cur.fetchone()
        if not p:
            raise HTTPException(404, "Partida não encontrada.")
        if p["status"] != "andamento":
            raise HTTPException(409, "Esta partida já terminou.")
        palavra = p["palavra"]
        cur.execute(f"SELECT letra FROM {J}forca_tentativas WHERE id_partida = %s", (id_partida,))
        tentadas = {r["letra"] for r in cur.fetchall()}
        if d.letra in tentadas:
            raise HTTPException(409, "Você já tentou essa letra.")
        acertou = d.letra in palavra
        cur.execute(f"INSERT INTO {J}forca_tentativas (id_partida, letra, acertou) VALUES (%s, %s, %s)", (id_partida, d.letra, int(acertou)))
        tentadas.add(d.letra)
        erros = sum(1 for l in tentadas if l not in palavra)
        venceu = all(c in tentadas for c in palavra)
        perdeu = (not venceu) and erros >= p["erros_max"]
        status, xp = "andamento", 0
        if venceu or perdeu:
            status = "vitoria" if venceu else "derrota"
            xp = (p["xp_por_vitoria"] or 0) if venceu else 0
            cur.execute(f"UPDATE {J}partidas SET status = 'concluida', resultado = %s, erros = %s, xp_ganho = %s, "
                        "finalizada_em = NOW(3) WHERE id_partida = %s", (status, erros, xp, id_partida))
            dar_xp(cur, uid, xp)
            avaliar_medalhas(cur, uid)
        else:
            cur.execute(f"UPDATE {J}partidas SET erros = %s WHERE id_partida = %s", (erros, id_partida))
        return {"acertou": acertou, "posicoes": [i for i, c in enumerate(palavra) if c == d.letra], "erros": erros,
                "status": status, "palavra": palavra if status != "andamento" else None, "xp": xp}



def _decorrido(cur, id_partida) -> float:
    cur.execute(f"SELECT TIMESTAMPDIFF(MICROSECOND, iniciada_em, NOW(3)) / 1000000 AS s FROM {J}partidas WHERE id_partida = %s", (id_partida,))
    return float(cur.fetchone()["s"])


def _encerrar_corrida(cur, uid, p):
    xp = p["pontuacao"] * (p["xp_por_acerto"] or 0)
    cur.execute(f"UPDATE {J}partidas SET status = 'concluida', resultado = 'tempo_esgotado', xp_ganho = %s, "
                "finalizada_em = NOW(3) WHERE id_partida = %s", (xp, p["id_partida"]))
    dar_xp(cur, uid, xp)
    avaliar_medalhas(cur, uid)
    return {"pontuacao": p["pontuacao"], "xp": xp}


def _partida_corrida(cur, id_partida, uid):
    cur.execute(f"SELECT p.id_partida, p.status, p.pontuacao, p.sequencia, p.x_atual, p.xp_ganho, j.xp_por_acerto, j.tempo_limite_s "
                f"FROM {J}partidas p JOIN {J}jogos j ON j.id_jogo = p.id_jogo "
                "WHERE p.id_partida = %s AND p.id_usuario = %s AND j.codigo = 'corrida' FOR UPDATE", (id_partida, uid))
    p = cur.fetchone()
    if not p:
        raise HTTPException(404, "Partida não encontrada.")
    return p


@router.post("/corrida/iniciar")
def corrida_iniciar(u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        j = _jogo(cur, "corrida")
        cur.execute(f"UPDATE {J}partidas SET status = 'abandonada' WHERE id_usuario = %s AND id_jogo = %s AND status = 'andamento'",
                    (uid, j["id_jogo"]))
        eq, x = nova_equacao()
        cur.execute(f"INSERT INTO {J}partidas (id_usuario, id_jogo, equacao_atual, x_atual) VALUES (%s, %s, %s, %s)", (uid, j["id_jogo"], eq, x))
        return {"id_partida": cur.lastrowid, "tempo_limite": j["tempo_limite_s"], "equacao": eq}


@router.post("/corrida/{id_partida}/responder")
def corrida_responder(id_partida: int, d: ValorIn, u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        p = _partida_corrida(cur, id_partida, uid)
        if p["status"] != "andamento":
            raise HTTPException(409, "Esta partida já terminou.")
        if _decorrido(cur, id_partida) > p["tempo_limite_s"] + TOLERANCIA_S:  
            return {"expirou": True, **_encerrar_corrida(cur, uid, p)}
        cur.execute(f"SELECT equacao_atual FROM {J}partidas WHERE id_partida = %s", (id_partida,))
        eq_atual = cur.fetchone()["equacao_atual"]
        acertou = d.valor == p["x_atual"]
        pontos = p["pontuacao"] + int(acertou)
        seq = p["sequencia"] + 1 if acertou else 0
        cur.execute(f"SELECT COALESCE(MAX(ordem), 0) + 1 AS o FROM {J}corrida_respostas WHERE id_partida = %s", (id_partida,))
        ordem = cur.fetchone()["o"]
        cur.execute(f"INSERT INTO {J}corrida_respostas (id_partida, ordem, equacao, x_correto, resposta_dada, acertou) "
                    "VALUES (%s, %s, %s, %s, %s, %s)", (id_partida, ordem, eq_atual, p["x_atual"], d.valor, int(acertou)))
        eq, x = nova_equacao()
        cur.execute(f"UPDATE {J}partidas SET pontuacao = %s, sequencia = %s, equacao_atual = %s, x_atual = %s WHERE id_partida = %s",
                    (pontos, seq, eq, x, id_partida))
        return {"expirou": False, "acertou": acertou, "x_correto": p["x_atual"], "pontuacao": pontos, "sequencia": seq, "equacao": eq}


@router.post("/corrida/{id_partida}/finalizar")
def corrida_finalizar(id_partida: int, u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        p = _partida_corrida(cur, id_partida, uid)
        if p["status"] == "concluida":  
            return {"pontuacao": p["pontuacao"], "xp": p["xp_ganho"]}
        if p["status"] != "andamento":
            raise HTTPException(409, "Esta partida foi abandonada.")
        if _decorrido(cur, id_partida) < p["tempo_limite_s"] - TOLERANCIA_S:
            raise HTTPException(409, "O tempo ainda não acabou.")
        return _encerrar_corrida(cur, uid, p)
