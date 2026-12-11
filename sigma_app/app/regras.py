
PS = 50                   
LIMIAR_REFORCO = 2        
XP_ACERTO_TESTE = 10
XP_ACERTO_TRILHA = 10
XP_BONUS_TRILHA = 20      
XP_ACERTO_SIMULADO = 5
XP_REDACAO = 15
LIMITE_SIMULADO = 90
POOL_GERADAS = 16         

def dar_xp(cur, id_usuario: int, xp: int):
    if xp:
        cur.execute("UPDATE sigma_usuarios.usuarios SET xp_total = xp_total + %s WHERE id_usuario = %s", (xp, id_usuario))


def somar_stats(cur, id_usuario: int, disciplina: str, respondidas: int, acertos: int):
    if not respondidas:
        return
    cur.execute(
        "INSERT INTO sigma_questoes.estatisticas_disciplina (id_usuario, id_disciplina, questoes_respondidas, acertos) "
        "SELECT %s, id_disciplina, %s, %s FROM sigma_questoes.disciplinas WHERE codigo = %s "
        "ON DUPLICATE KEY UPDATE questoes_respondidas = questoes_respondidas + VALUES(questoes_respondidas), "
        "acertos = acertos + VALUES(acertos)",
        (id_usuario, respondidas, acertos, disciplina),
    )


def plano_do_usuario(cur, id_usuario: int):
   
    cur.execute(
        "SELECT a.codigo, r.precisa_reforco FROM sigma_questoes.diagnostico_resultados r "
        "JOIN sigma_questoes.assuntos a ON a.id_assunto = r.id_assunto WHERE r.id_usuario = %s",
        (id_usuario,),
    )
    linhas = cur.fetchall()
    if not linhas:
        return None
    reforco = {r["codigo"] for r in linhas if r["precisa_reforco"]}
    return reforco or {r["codigo"] for r in linhas}


def _trilhas_completas(cur, id_usuario: int, disciplina: str) -> bool:
    plano = plano_do_usuario(cur, id_usuario)
    if not plano:
        return False
    cur.execute(
        "SELECT a.codigo, COUNT(*) AS n FROM sigma_questoes.trilha_progresso t "
        "JOIN sigma_questoes.assuntos a ON a.id_assunto = t.id_assunto "
        "JOIN sigma_questoes.disciplinas d ON d.id_disciplina = a.id_disciplina "
        "WHERE t.id_usuario = %s AND d.codigo = %s AND t.melhor_pct >= %s GROUP BY a.codigo",
        (id_usuario, disciplina, PS),
    )
    feitos = {r["codigo"]: r["n"] for r in cur.fetchall()}
    cur.execute(
        "SELECT a.codigo FROM sigma_questoes.assuntos a JOIN sigma_questoes.disciplinas d ON d.id_disciplina = a.id_disciplina "
        "WHERE d.codigo = %s AND a.no_diagnostico = 1", (disciplina,),
    )
    da_disciplina = [r["codigo"] for r in cur.fetchall() if r["codigo"] in plano]
    return bool(da_disciplina) and all(feitos.get(c, 0) >= 3 for c in da_disciplina)


def avaliar_medalhas(cur, id_usuario: int):
    
    cur.execute("SELECT xp_total FROM sigma_usuarios.usuarios WHERE id_usuario = %s", (id_usuario,))
    xp = cur.fetchone()["xp_total"]
    cur.execute(
        "SELECT COALESCE(SUM(questoes_respondidas),0) AS v, COALESCE(SUM(acertos),0) AS a "
        "FROM sigma_questoes.estatisticas_disciplina WHERE id_usuario = %s", (id_usuario,),
    )
    st = cur.fetchone()
    cur.execute(
        "SELECT COUNT(*) AS n FROM sigma_jogos.partidas WHERE id_usuario = %s AND resultado IN ('vitoria','tempo_esgotado')",
        (id_usuario,),
    )
    jogos = cur.fetchone()["n"]
    cond = {
        "samambaia": int(st["v"]) + jogos > 0,
        "cardeal": int(st["a"]) >= 10,
        "coruja": _trilhas_completas(cur, id_usuario, "pt"),
        "aranha": _trilhas_completas(cur, id_usuario, "mat"),
        "vaga-lume": jogos > 0,
        "urso-negro": xp // 100 + 1 >= 3,
    }
    for codigo, ok in cond.items():
        if ok:
            cur.execute(
                "INSERT IGNORE INTO sigma_usuarios.usuario_medalhas (id_usuario, id_medalha) "
                "SELECT %s, id_medalha FROM sigma_usuarios.medalhas WHERE codigo = %s",
                (id_usuario, codigo),
            )