import random

from fastapi import APIRouter, Depends, HTTPException

from . import geradores
from .db import banco
from .regras import (LIMIAR_REFORCO, LIMITE_SIMULADO, POOL_GERADAS, PS, XP_ACERTO_SIMULADO, XP_ACERTO_TESTE,
                     XP_ACERTO_TRILHA, XP_BONUS_TRILHA, avaliar_medalhas, dar_xp, plano_do_usuario, somar_stats)
from .schemas import FinalizarIn, RespostaIn, SimuladoIn, TrilhaIn
from .seguranca import usuario_atual

router = APIRouter(prefix="/api", tags=["conteúdo"])
Q = "sigma_questoes."



def _itens_do_banco(cur, linhas):
   
    ids = [r["id_questao"] for r in linhas]
    alts: dict[int, list] = {}
    if ids:
        cur.execute(f"SELECT id_questao, texto, correta FROM {Q}alternativas WHERE id_questao IN ({','.join(['%s'] * len(ids))})", ids)
        for r in cur.fetchall():
            alts.setdefault(r["id_questao"], []).append((r["texto"], bool(r["correta"])))
    itens = []
    for r in linhas:
        a = list(alts.get(r["id_questao"], []))
        random.shuffle(a)
        itens.append({"id_assunto": r["id_assunto"], "id_questao": r["id_questao"], "origem": "banco",
                      "enunciado": r["enunciado"], "explicacao": r["explicacao"], "alternativas": a})
    return itens


def _nova_sessao(cur, uid, tipo, itens, id_assunto=None, id_nivel=None):
    cur.execute(f"UPDATE {Q}sessoes_questoes SET status = 'abandonada' "
                "WHERE id_usuario = %s AND tipo = %s AND status = 'andamento'", (uid, tipo))
    cur.execute(f"INSERT INTO {Q}sessoes_questoes (id_usuario, tipo, id_assunto, id_nivel, total) "
                "VALUES (%s, %s, %s, %s, %s)", (uid, tipo, id_assunto, id_nivel, len(itens)))
    sid = cur.lastrowid
    for pos, it in enumerate(itens, start=1):
        cur.execute(f"INSERT INTO {Q}sessao_itens (id_sessao, posicao, id_assunto, id_questao, origem, enunciado, explicacao) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (sid, pos, it["id_assunto"], it["id_questao"], it["origem"], it["enunciado"], it["explicacao"]))
        id_item = cur.lastrowid
        cur.executemany(f"INSERT INTO {Q}sessao_alternativas (id_item, posicao, texto, correta) VALUES (%s, %s, %s, %s)",
                        [(id_item, i, t, int(c)) for i, (t, c) in enumerate(it["alternativas"])])
    return sid


def _publicar(cur, sid):

    cur.execute(f"SELECT i.id_item, a.codigo AS assunto, i.enunciado FROM {Q}sessao_itens i "
                f"JOIN {Q}assuntos a ON a.id_assunto = i.id_assunto WHERE i.id_sessao = %s ORDER BY i.posicao", (sid,))
    itens = cur.fetchall()
    cur.execute(f"SELECT sa.id_item, sa.texto FROM {Q}sessao_alternativas sa JOIN {Q}sessao_itens i ON i.id_item = sa.id_item "
                "WHERE i.id_sessao = %s ORDER BY sa.id_item, sa.posicao", (sid,))
    alts: dict[int, list] = {}
    for r in cur.fetchall():
        alts.setdefault(r["id_item"], []).append(r["texto"])
    return [{"id_item": i["id_item"], "assunto": i["assunto"], "enunciado": i["enunciado"],
             "alternativas": alts.get(i["id_item"], [])} for i in itens]


def _sessao(cur, sid, uid, travar=False):
    cur.execute(f"SELECT * FROM {Q}sessoes_questoes WHERE id_sessao = %s AND id_usuario = %s" + (" FOR UPDATE" if travar else ""),
                (sid, uid))
    s = cur.fetchone()
    if not s:
        raise HTTPException(404, "Sessão não encontrada.")
    return s



@router.post("/diagnostico/iniciar")
def diagnostico_iniciar(u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        cur.execute(f"SELECT 1 FROM {Q}diagnostico_resultados WHERE id_usuario = %s LIMIT 1", (uid,))
        if cur.fetchone():
            raise HTTPException(409, "Você já fez o teste inicial.")
        cur.execute(f"SELECT q.id_questao, q.id_assunto, q.enunciado, q.explicacao FROM {Q}questoes q "
                    f"JOIN {Q}assuntos a ON a.id_assunto = q.id_assunto "
                    "WHERE q.ativo = 1 AND q.id_nivel = 0 AND a.no_diagnostico = 1 ORDER BY a.ordem, q.id_questao")
        linhas = cur.fetchall()
        if not linhas:
            raise HTTPException(503, "O banco de questões do teste inicial está vazio.")
        sid = _nova_sessao(cur, uid, "diagnostico", _itens_do_banco(cur, linhas))
        return {"id_sessao": sid, "itens": _publicar(cur, sid)}



@router.post("/trilhas/iniciar")
def trilha_iniciar(d: TrilhaIn, u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        cur.execute(f"SELECT id_assunto FROM {Q}assuntos WHERE codigo = %s AND no_diagnostico = 1", (d.assunto,))
        a = cur.fetchone()
        if not a:
            raise HTTPException(404, "Assunto não encontrado.")
        plano = plano_do_usuario(cur, uid)
        if plano is None:
            raise HTTPException(409, "Faça o teste inicial antes de abrir as trilhas.")
        if d.assunto not in plano:
            raise HTTPException(403, "Este assunto não faz parte do seu plano de estudo.")
        if d.nivel > 1:
            cur.execute(f"SELECT melhor_pct FROM {Q}trilha_progresso WHERE id_usuario = %s AND id_assunto = %s AND id_nivel = %s",
                        (uid, a["id_assunto"], d.nivel - 1))
            p = cur.fetchone()
            if not p or p["melhor_pct"] < PS:
                raise HTTPException(403, "Conclua o nível anterior para dissipar a névoa deste.")
        cur.execute(f"SELECT id_questao, id_assunto, enunciado, explicacao FROM {Q}questoes "
                    "WHERE ativo = 1 AND id_assunto = %s AND id_nivel = %s ORDER BY id_questao", (a["id_assunto"], d.nivel))
        linhas = cur.fetchall()
        if not linhas:
            raise HTTPException(404, "Ainda não há questões neste nível.")
        sid = _nova_sessao(cur, uid, "trilha", _itens_do_banco(cur, linhas), a["id_assunto"], d.nivel)
        return {"id_sessao": sid, "itens": _publicar(cur, sid)}



@router.post("/sessoes/{id_sessao}/responder")
def responder(id_sessao: int, d: RespostaIn, u: dict = Depends(usuario_atual)):
    with banco() as cur:
        s = _sessao(cur, id_sessao, u["id_usuario"])
        if s["tipo"] == "simulado":
            raise HTTPException(400, "Simulados são corrigidos ao finalizar.")
        if s["status"] != "andamento":
            raise HTTPException(409, "Esta sessão já foi encerrada.")
        cur.execute(f"SELECT id_item, explicacao, acertou, escolhida_pos FROM {Q}sessao_itens "
                    "WHERE id_item = %s AND id_sessao = %s FOR UPDATE", (d.id_item, id_sessao))
        it = cur.fetchone()
        if not it:
            raise HTTPException(404, "Questão não encontrada nesta sessão.")
        cur.execute(f"SELECT posicao, correta FROM {Q}sessao_alternativas WHERE id_item = %s ORDER BY posicao", (d.id_item,))
        alts = cur.fetchall()
        if d.escolha >= len(alts):
            raise HTTPException(422, "Alternativa inválida.")
        certa = next(a["posicao"] for a in alts if a["correta"])
        if it["acertou"] is None:  
            ok = bool(alts[d.escolha]["correta"])
            cur.execute(f"UPDATE {Q}sessao_itens SET escolhida_pos = %s, acertou = %s, respondida_em = NOW() WHERE id_item = %s",
                        (d.escolha, int(ok), d.id_item))
        else:
            ok = bool(it["acertou"])
        return {"correta": ok, "correta_pos": certa, "explicacao": it["explicacao"]}



def _aplicar_respostas_simulado(cur, sid, respostas):
    cur.execute(f"SELECT sa.id_item, sa.posicao, sa.correta FROM {Q}sessao_alternativas sa "
                f"JOIN {Q}sessao_itens i ON i.id_item = sa.id_item WHERE i.id_sessao = %s", (sid,))
    gab: dict[int, dict[int, int]] = {}
    for r in cur.fetchall():
        gab.setdefault(r["id_item"], {})[r["posicao"]] = int(r["correta"])
    ultimas = {}
    for r in respostas:
        if r.id_item not in gab or r.escolha not in gab[r.id_item]:
            raise HTTPException(422, "Resposta inválida para este simulado.")
        ultimas[r.id_item] = r.escolha
    cur.executemany(f"UPDATE {Q}sessao_itens SET escolhida_pos = %s, acertou = %s, respondida_em = NOW() WHERE id_item = %s",
                    [(esc, gab[i][esc], i) for i, esc in ultimas.items()])


@router.post("/sessoes/{id_sessao}/finalizar")
def finalizar(id_sessao: int, d: FinalizarIn, u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        s = _sessao(cur, id_sessao, uid, travar=True)
        if s["status"] != "andamento":
            raise HTTPException(409, "Esta sessão já foi encerrada.")
        tipo = s["tipo"]
        if tipo == "simulado":
            _aplicar_respostas_simulado(cur, id_sessao, d.respostas)
        cur.execute(f"SELECT i.id_item, i.acertou, a.codigo AS assunto, dc.codigo AS disc FROM {Q}sessao_itens i "
                    f"JOIN {Q}assuntos a ON a.id_assunto = i.id_assunto JOIN {Q}disciplinas dc ON dc.id_disciplina = a.id_disciplina "
                    "WHERE i.id_sessao = %s ORDER BY i.posicao", (id_sessao,))
        itens = cur.fetchall()
        if tipo != "simulado" and any(i["acertou"] is None for i in itens):
            raise HTTPException(409, "Responda todas as questões antes de finalizar.")
        respondidas = [i for i in itens if i["acertou"] is not None]
        acertos = sum(1 for i in respondidas if i["acertou"])
        por_disc: dict[str, list] = {}
        for i in respondidas:
            v = por_disc.setdefault(i["disc"], [0, 0])
            v[0] += 1
            v[1] += int(bool(i["acertou"]))

        if tipo == "diagnostico":
            por_assunto = {i["assunto"]: 0 for i in itens}
            for i in respondidas:
                por_assunto[i["assunto"]] += int(bool(i["acertou"]))
            cur.execute(f"SELECT codigo, id_assunto FROM {Q}assuntos WHERE no_diagnostico = 1")
            ids = {r["codigo"]: r["id_assunto"] for r in cur.fetchall()}
            cur.execute(f"DELETE FROM {Q}diagnostico_resultados WHERE id_usuario = %s", (uid,))
            cur.executemany(f"INSERT INTO {Q}diagnostico_resultados (id_usuario, id_assunto, acertos, precisa_reforco, id_sessao) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            [(uid, ids[c], n, int(n < LIMIAR_REFORCO), id_sessao) for c, n in por_assunto.items()])
            xp = XP_ACERTO_TESTE * acertos
            resultado = {"acertos": acertos, "total": len(itens), "xp": xp, "s": por_assunto,
                         "w": [c for c, n in por_assunto.items() if n < LIMIAR_REFORCO]}
        elif tipo == "trilha":
            total = len(itens)
            pct = int(acertos * 100 / total + 0.5)
            cur.execute(f"SELECT melhor_pct FROM {Q}trilha_progresso WHERE id_usuario = %s AND id_assunto = %s AND id_nivel = %s FOR UPDATE",
                        (uid, s["id_assunto"], s["id_nivel"]))
            ant = cur.fetchone()
            bonus = XP_BONUS_TRILHA if pct >= PS and (ant is None or ant["melhor_pct"] < PS) else 0
            cur.execute(f"INSERT INTO {Q}trilha_progresso (id_usuario, id_assunto, id_nivel, melhor_pct, concluido_em) "
                        "VALUES (%s, %s, %s, %s, IF(%s >= %s, NOW(), NULL)) "
                        "ON DUPLICATE KEY UPDATE melhor_pct = GREATEST(melhor_pct, VALUES(melhor_pct)), "
                        "concluido_em = IF(concluido_em IS NULL AND VALUES(melhor_pct) >= %s, NOW(), concluido_em)",
                        (uid, s["id_assunto"], s["id_nivel"], pct, pct, PS, PS))
            xp = XP_ACERTO_TRILHA * acertos + bonus
            resultado = {"c": acertos, "n": total, "pct": pct, "bonus": bonus, "xp": xp}
        else:  # simulado
            xp = XP_ACERTO_SIMULADO * acertos
            por_disciplina: dict[str, list] = {}
            por_assunto: dict[str, list] = {}
            for i in itens:
                pd = por_disciplina.setdefault(i["disc"], [0, 0])
                pa = por_assunto.setdefault(i["assunto"], [0, 0])
                pd[1] += 1
                pa[1] += 1
                if i["acertou"]:
                    pd[0] += 1
                    pa[0] += 1
            cur.execute(f"SELECT i.id_item, i.enunciado, i.explicacao, i.escolhida_pos, i.acertou, a.codigo AS assunto "
                        f"FROM {Q}sessao_itens i JOIN {Q}assuntos a ON a.id_assunto = i.id_assunto "
                        "WHERE i.id_sessao = %s ORDER BY i.posicao", (id_sessao,))
            rev = cur.fetchall()
            cur.execute(f"SELECT sa.id_item, sa.posicao, sa.texto, sa.correta FROM {Q}sessao_alternativas sa "
                        f"JOIN {Q}sessao_itens i ON i.id_item = sa.id_item WHERE i.id_sessao = %s ORDER BY sa.id_item, sa.posicao",
                        (id_sessao,))
            alts: dict[int, list] = {}
            for r in cur.fetchall():
                alts.setdefault(r["id_item"], []).append(r)
            revisao = [{"enunciado": r["enunciado"], "explicacao": r["explicacao"], "assunto": r["assunto"],
                        "alternativas": [a["texto"] for a in alts[r["id_item"]]],
                        "correta_pos": next(a["posicao"] for a in alts[r["id_item"]] if a["correta"]),
                        "escolha": r["escolhida_pos"], "acertou": bool(r["acertou"])} for r in rev]
            resultado = {"acertos": acertos, "total": len(itens), "xp": xp, "por_disciplina": por_disciplina,
                         "por_assunto": por_assunto, "revisao": revisao}

        for disc, (vistas, ok) in por_disc.items():
            somar_stats(cur, uid, disc, vistas, ok)
        dar_xp(cur, uid, xp)
        cur.execute(f"UPDATE {Q}sessoes_questoes SET status = 'concluida', acertos = %s, xp_ganho = %s, finalizada_em = NOW() "
                    "WHERE id_sessao = %s", (acertos, xp, id_sessao))
        avaliar_medalhas(cur, uid)
        return resultado



def _pool(cur, assunto):

    cur.execute(f"SELECT id_questao, id_assunto, enunciado, explicacao FROM {Q}questoes WHERE id_assunto = %s AND ativo = 1",
                (assunto["id_assunto"],))
    itens = _itens_do_banco(cur, cur.fetchall())
    vistos = {i["enunciado"] for i in itens}
    cur.execute(f"SELECT codigo FROM {Q}geradores WHERE id_assunto = %s AND ativo = 1", (assunto["id_assunto"],))
    funcs = [geradores.REGISTRO[r["codigo"]] for r in cur.fetchall() if r["codigo"] in geradores.REGISTRO]
    novas = []
    for _ in range(150 if funcs else 0):
        if len(novas) >= POOL_GERADAS:
            break
        g = random.choice(funcs)()
        if not g or g["enunciado"] in vistos:
            continue
        vistos.add(g["enunciado"])
        alts = [(g["certa"], True)] + [(t, False) for t in g["erradas"]]
        random.shuffle(alts)
        novas.append({"id_assunto": assunto["id_assunto"], "id_questao": None, "origem": "gerada",
                      "enunciado": g["enunciado"], "explicacao": g["explicacao"], "alternativas": alts})
    pool = itens + novas
    random.shuffle(pool)
    return pool


@router.post("/simulados/gerar")
def simulado_gerar(d: SimuladoIn, u: dict = Depends(usuario_atual)):
    pedido = {"pt": d.pt, "mat": d.mat}
    total = d.pt.n + d.mat.n
    if total <= 0:
        raise HTTPException(422, "Escolha quantas questões quer em ao menos uma disciplina.")
    if total > LIMITE_SIMULADO:
        raise HTTPException(422, f"O limite é de {LIMITE_SIMULADO} questões por simulado. Você pediu {total}.")
    with banco() as cur:
        cur.execute(f"SELECT codigo, nome FROM {Q}disciplinas")
        nomes = {r["codigo"]: r["nome"] for r in cur.fetchall()}
        itens = []
        for disc, cfg in pedido.items():
            if cfg.n <= 0:
                continue
            if not cfg.assuntos:
                raise HTTPException(422, f"Selecione ao menos um assunto de {nomes[disc]}.")
            codigos = sorted(set(cfg.assuntos))
            cur.execute(f"SELECT a.id_assunto, a.codigo FROM {Q}assuntos a JOIN {Q}disciplinas dc ON dc.id_disciplina = a.id_disciplina "
                        f"WHERE dc.codigo = %s AND a.codigo IN ({','.join(['%s'] * len(codigos))})", [disc, *codigos])
            assuntos = cur.fetchall()
            if len(assuntos) != len(codigos):
                raise HTTPException(422, f"Há assuntos inválidos em {nomes[disc]}.")
            pools = [_pool(cur, a) for a in assuntos]
            disponivel = sum(len(p) for p in pools)
            if cfg.n > disponivel:
                raise HTTPException(422, f"{nomes[disc]} tem só {disponivel} questões nos assuntos escolhidos. "
                                         "Reduza a quantidade ou marque mais assuntos.")
            saida = []
            while len(saida) < cfg.n:  
                moveu = False
                for p in pools:
                    if len(saida) < cfg.n and p:
                        saida.append(p.pop(0))
                        moveu = True
                if not moveu:
                    break
            itens += saida
        sid = _nova_sessao(cur, u["id_usuario"], "simulado", itens)
        return {"id_sessao": sid, "itens": _publicar(cur, sid)}


@router.get("/simulados/historico")
def simulado_historico(u: dict = Depends(usuario_atual)):
    with banco() as cur:
        cur.execute(f"SELECT id_sessao, total, acertos, finalizada_em FROM {Q}sessoes_questoes "
                    "WHERE id_usuario = %s AND tipo = 'simulado' AND status = 'concluida' "
                    "ORDER BY finalizada_em DESC, id_sessao DESC LIMIT 20", (u["id_usuario"],))
        sessoes = cur.fetchall()
        det: dict[int, dict] = {}
        if sessoes:
            ids = [s["id_sessao"] for s in sessoes]
            cur.execute(f"SELECT i.id_sessao, dc.codigo AS disc, COUNT(*) AS t, SUM(i.acertou = 1) AS c FROM {Q}sessao_itens i "
                        f"JOIN {Q}assuntos a ON a.id_assunto = i.id_assunto JOIN {Q}disciplinas dc ON dc.id_disciplina = a.id_disciplina "
                        f"WHERE i.id_sessao IN ({','.join(['%s'] * len(ids))}) GROUP BY i.id_sessao, dc.codigo", ids)
            for r in cur.fetchall():
                det.setdefault(r["id_sessao"], {})[r["disc"]] = [int(r["c"] or 0), int(r["t"])]
    return [{"id": s["id_sessao"], "d": s["finalizada_em"].strftime("%d/%m/%Y"), "n": s["total"], "c": s["acertos"],
             "s": {"pt": [0, 0], "mat": [0, 0], **det.get(s["id_sessao"], {})}} for s in sessoes]