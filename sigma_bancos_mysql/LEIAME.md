# SIGMA · bancos de dados MySQL
Leia para instalar o banco de dados em sua máquina.
Três bancos no **mesmo servidor MySQL 8.0.16+** (usa `CHECK` e colunas geradas). Relacionam-se por chave estrangeira entre bancos.

| Banco | O que guarda |
|---|---|
| `sigma_usuarios` | contas, sessões de login, configurações, medalhas |
| `sigma_questoes` | disciplinas, assuntos, **questões e alternativas**, geradores de questões, sessões de prática (teste inicial, trilhas, simulados), progresso e **redações** |
| `sigma_jogos` | catálogo e regras dos jogos, palavras da Forca, partidas, tentativas e respostas |

```
sigma_usuarios.usuarios ◄── sigma_questoes.(sessoes_questoes, estatisticas_disciplina, diagnostico_resultados,
        ▲                                    trilha_progresso, redacoes)
        └────────────────── sigma_jogos.partidas ──► sigma_jogos.jogos ──► sigma_questoes.disciplinas
```

## Instalação (nesta ordem)

Dentro desta pasta:

```
mysql -u root -p --default-character-set=utf8mb4 < instalar_tudo.sql
```
(isso roda os arquivos 01 a 04 na ordem certa). Depois crie o usuário da aplicação:

1. Abra `00_usuario_aplicacao.sql` e **SUA SENHA`** 
2. `mysql -u root -p < 00_usuario_aplicacao.sql`
3. Use essa mesma senha em `DB_PASSWORD` no `.env` do outro ZIP.

Pelo MySQL Workbench: abra e execute cada arquivo, na ordem 01, 02, 03, 04, 00.

## Arquivos
- `01_sigma_usuarios.sql`: estrutura + as 6 medalhas.
- `02_sigma_questoes.sql`: estrutura (conteúdo, sessões, progresso, redações).
- `03_sigma_questoes_dados.sql`: disciplinas, 11 assuntos, **64 questões** (extraídas do seu HTML), 20 geradores de questões numéricas, 5 competências do Enem e 3 temas de redação.
- `04_sigma_jogos.sql`: estrutura + Forca (25 XP, 6 erros), Corrida (5 XP por acerto, 40 s) e 7 palavras.
- `00_usuario_aplicacao.sql`: usuário `sigma_app` só com SELECT/INSERT/UPDATE/DELETE nos três bancos.

Rode os arquivos 03 e 04 **uma única vez** (as questões entram com número fixo; repetir dá erro de chave duplicada). Para recomeçar do zero: `DROP DATABASE sigma_jogos; DROP DATABASE sigma_questoes; DROP DATABASE sigma_usuarios;` e instale de novo.

## Pontos de projeto
- **Gabarito protegido:** o aluno nunca recebe a alternativa certa antes de responder. As telas são montadas a partir de `sessao_itens` e `sessao_alternativas`, uma cópia do que foi mostrado.
- **Questões geradas:** `geradores.codigo` aponta para uma função em `app/geradores.py`. A questão gerada é gravada na sessão (`origem = 'gerada'`) e `id_questao` fica `NULL`.
- **Regras dos jogos no banco** (`jogos.xp_por_vitoria`, `xp_por_acerto`, `erros_max`, `tempo_limite_s`): para mudar o tempo da Corrida basta um `UPDATE`.
- **Nível do aluno** é coluna calculada (`xp_total DIV 100 + 1`).
- **Notas da redação** só aceitam 0, 40, 80, 120, 160 ou 200 (`CHECK`) e o total é coluna calculada.
- Cada aluno só enxerga as próprias linhas: todas as consultas da aplicação filtram por `id_usuario`.
