from fastapi import APIRouter, Depends, HTTPException

from .db import banco
from .regras import LIMITE_SIMULADO, PS
from .schemas import ConfigIn, ZerarIn
from .seguranca import usuario_atual

router = APIRouter(prefix="/api", tags=["perfil"])


@router.get("/catalogo")
def catalogo():
    
    with banco() as cur:
        cur.execute(
            "SELECT a.codigo, d.codigo AS disc, a.nome, a.competencia_enem AS comp, a.no_diagnostico AS diag, "
            "(SELECT COUNT(*) FROM sigma_questoes.questoes q WHERE q.id_assunto = a.id_assunto AND q.ativo = 1) "
            "+ IF(EXISTS(SELECT 1 FROM sigma_questoes.geradores g WHERE g.id_assunto = a.id_assunto AND g.ativo = 1), 16, 0) "
            "AS disponiveis "
            "FROM sigma_questoes.assuntos a JOIN sigma_questoes.disciplinas d ON d.id_disciplina = a.id_disciplina "
            "ORDER BY a.ordem")
        assuntos = [{**r, "diag": bool(r["diag"]), "disponiveis": int(r["disponiveis"])} for r in cur.fetchall()]
        cur.execute("SELECT codigo, nome, descricao FROM sigma_questoes.competencias_redacao ORDER BY id_competencia")
        competencias = cur.fetchall()
        cur.execute("SELECT titulo FROM sigma_questoes.temas_redacao WHERE ativo = 1 ORDER BY id_tema")
        temas = [r["titulo"] for r in cur.fetchall()]
    return {"assuntos": assuntos, "competencias": competencias, "temas": temas,
            "ps": PS, "limite_simulado": LIMITE_SIMULADO}


@router.get("/estado")
def estado(u: dict = Depends(usuario_atual)):
    uid = u["id_usuario"]
    with banco() as cur:
        cur.execute("SELECT nome, email, xp_total FROM sigma_usuarios.usuarios WHERE id_usuario = %s", (uid,))
        usr = cur.fetchone()
        st = {"pt": [0, 0], "mat": [0, 0]}
        cur.execute("SELECT d.codigo, e.questoes_respondidas AS v, e.acertos AS a "
                    "FROM sigma_questoes.estatisticas_disciplina e "
                    "JOIN sigma_questoes.disciplinas d ON d.id_disciplina = e.id_disciplina WHERE e.id_usuario = %s", (uid,))
        for r in cur.fetchall():
            st[r["codigo"]] = [int(r["v"]), int(r["a"])]
        cur.execute("SELECT a.codigo, t.id_nivel, t.melhor_pct FROM sigma_questoes.trilha_progresso t "
                    "JOIN sigma_questoes.assuntos a ON a.id_assunto = t.id_assunto WHERE t.id_usuario = %s", (uid,))
        d = {f"{r['codigo']}{r['id_nivel'] - 1}": int(r["melhor_pct"]) for r in cur.fetchall()}
        cur.execute("SELECT a.codigo, r.acertos, r.precisa_reforco FROM sigma_questoes.diagnostico_resultados r "
                    "JOIN sigma_questoes.assuntos a ON a.id_assunto = r.id_assunto WHERE r.id_usuario = %s "
                    "ORDER BY a.ordem", (uid,))
        linhas = cur.fetchall()
        dg = ({"w": [r["codigo"] for r in linhas if r["precisa_reforco"]],
               "s": {r["codigo"]: int(r["acertos"]) for r in linhas}} if linhas else None)
        cur.execute("SELECT COUNT(*) AS n FROM sigma_jogos.partidas WHERE id_usuario = %s "
                    "AND resultado IN ('vitoria','tempo_esgotado')", (uid,))
        g = int(cur.fetchone()["n"])
        cur.execute("SELECT tema, som, reduzir_movimento FROM sigma_usuarios.configuracoes WHERE id_usuario = %s", (uid,))
        c = cur.fetchone() or {"tema": "auto", "som": 1, "reduzir_movimento": 0}
        cur.execute("SELECT m.codigo, m.nome, m.descricao, m.icone, (um.id_usuario IS NOT NULL) AS ok "
                    "FROM sigma_usuarios.medalhas m LEFT JOIN sigma_usuarios.usuario_medalhas um "
                    "ON um.id_medalha = m.id_medalha AND um.id_usuario = %s ORDER BY m.id_medalha", (uid,))
        med = [{**r, "ok": bool(r["ok"])} for r in cur.fetchall()]
    return {"n": usr["nome"], "email": usr["email"], "xp": int(usr["xp_total"]), "st": st, "d": d, "dg": dg, "g": g,
            "cf": {"th": c["tema"], "sn": int(c["som"]), "rm": int(c["reduzir_movimento"])}, "med": med}


@router.put("/config")
def salvar_config(d: ConfigIn, u: dict = Depends(usuario_atual)):
    with banco() as cur:
        cur.execute("INSERT INTO sigma_usuarios.configuracoes (id_usuario, tema, som, reduzir_movimento) "
                    "VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE tema = VALUES(tema), som = VALUES(som), "
                    "reduzir_movimento = VALUES(reduzir_movimento)", (u["id_usuario"], d.th, d.sn, d.rm))
    return {"ok": True}


@router.post("/progresso/zerar")
def zerar(d: ZerarIn, u: dict = Depends(usuario_atual)):
   
    if not d.confirmar:
        raise HTTPException(400, "Confirmação necessária.")
    uid = u["id_usuario"]
    with banco() as cur:
        for sql in (
            "DELETE FROM sigma_questoes.sessoes_questoes WHERE id_usuario = %s",
            "DELETE FROM sigma_questoes.diagnostico_resultados WHERE id_usuario = %s",
            "DELETE FROM sigma_questoes.trilha_progresso WHERE id_usuario = %s",
            "DELETE FROM sigma_questoes.estatisticas_disciplina WHERE id_usuario = %s",
            "DELETE FROM sigma_jogos.partidas WHERE id_usuario = %s",
            "DELETE FROM sigma_usuarios.usuario_medalhas WHERE id_usuario = %s",
            "UPDATE sigma_usuarios.usuarios SET xp_total = 0 WHERE id_usuario = %s",
        ):
            cur.execute(sql, (uid,))
    return {"ok": True}