# SIGMA · IFPA Campus Belém — interface + servidor Python

O navegador só desenha as telas (`index.html`). Toda a lógica fica no Python (FastAPI) e todos os dados ficam no MySQL.
Nada é guardado no navegador (sem `localStorage`).

```
sigma_app/
├── index.html          só interface e rotas (#tr, #jg, #sm, #rd, #pf, #cf); fala com /api
├── static/             imagens públicas (fundo do IFPA)
├── app/
│   ├── main.py         servidor FastAPI (entrega o index.html e a API)
│   ├── auth.py         cadastro, login, logout (Argon2id + cookie HttpOnly)
│   ├── perfil.py       catálogo, estado do aluno, configurações, zerar progresso
│   ├── conteudo.py     teste inicial, trilhas e simulados (correção, XP, bônus)
│   ├── jogos.py        Forca e Corrida das equações (o servidor sorteia, confere e cronometra)
│   ├── redacao.py      redações, pré-análise e rubrica do Enem
│   ├── geradores.py    questões numéricas geradas na hora (simulados)
│   ├── analise.py      pré-análise automática de estrutura da redação
│   ├── regras.py       XP, estatísticas, plano de estudo e medalhas
│   └── config.py, db.py, schemas.py, seguranca.py
├── requirements.txt
└── .env.example
```

## Como rodar

1. Instale o **MySQL 8.0.16 ou mais novo** e o **Python 3.10+**.
2. Crie os bancos com o outro ZIP (`sigma_bancos_mysql.zip`, siga o `LEIAME.md` dele).
3. Nesta pasta, crie o ambiente e instale as dependências:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)   |   source .venv/bin/activate   (Linux/macOS)
   pip install -r requirements.txt
   ```
4. Copie `.env.example` para `.env` e preencha `DB_PASSWORD` com a senha do usuário `sigma_app`.
5. Inicie:
   ```
   uvicorn app.main:app --reload
   ```
6. Abra **http://127.0.0.1:8000**. Não abra o `index.html` com duplo clique: ele precisa ser entregue pelo servidor.

Teste rápido da conexão: http://127.0.0.1:8000/api/saude deve responder `{"status":"ok"}`.

## O que mudou em relação à versão com localStorage

| Antes (navegador) | Agora (servidor) |
|---|---|
| Contas e senha (hash simples) no `localStorage` | `sigma_usuarios`: senha com Argon2id, sessão por cookie `HttpOnly`, limite de 5 tentativas de login em 10 min |
| Banco de questões dentro do HTML | `sigma_questoes`: tabelas `questoes` e `alternativas` (64 questões importadas do seu HTML) |
| Correção e XP calculados no navegador | O servidor corrige. A alternativa certa só sai depois que o aluno responde (simulados: só ao finalizar) |
| Forca e Corrida sorteadas e cronometradas no navegador | `sigma_jogos`: o servidor sorteia, confere cada jogada e valida o tempo (40 s + 3 s de folga) |
| Medalhas calculadas na tela | Concedidas pelo servidor e guardadas em `usuario_medalhas` |
| Tema, som e movimento no `localStorage` | Tabela `configuracoes`, por aluno |

Regras de XP (em `app/regras.py` e na tabela `jogos`): teste e trilha +10 por acerto; bônus +20 na primeira conclusão de um nível (≥ 50%); simulado +5 por acerto; redação salva +15; Forca +25 por vitória; Corrida +5 por equação.

- **Senha mínima de 8 caracteres**  ela protege dados num banco de verdade. A tela já avisa.
- **Só `index.html` e `static/` são públicos.** O código Python e o `.env` nunca são entregues ao navegador.
- **Zerar progresso** mantém as redações (a mensagem da tela só fala em XP, níveis, medalhas e teste inicial).
- Contas e progresso que existiam só no `localStorage` **não são migrados**: é preciso cadastrar de novo.

## Como acrescentar questões
Insira em `sigma_questoes.questoes` (`id_assunto`, `id_nivel` 0 = teste inicial, 1/2/3 = fácil/média/difícil, `enunciado`, `explicacao`) e as 4 linhas de `alternativas` (exatamente **uma** com `correta = 1`). Não precisa mexer no código nem no HTML.
Para um assunto novo, insira em `assuntos` (`no_diagnostico = 1` coloca no teste inicial e nas trilhas).

## Rotas da API (resumo)
`POST /api/auth/registrar|entrar|sair` · `GET /api/auth/eu` · `GET /api/catalogo` · `GET /api/estado` · `PUT /api/config` · `POST /api/progresso/zerar`
`POST /api/diagnostico/iniciar` · `POST /api/trilhas/iniciar` · `POST /api/sessoes/{id}/responder|finalizar`
`POST /api/simulados/gerar` · `GET /api/simulados/historico`
`POST /api/jogos/forca/iniciar` · `POST /api/jogos/forca/{id}/letra` · `POST /api/jogos/corrida/iniciar|{id}/responder|{id}/finalizar`
`GET|POST /api/redacoes` · `PUT /api/redacoes/{id}/avaliacao` · `DELETE /api/redacoes/{id}`
Documentação interativa: coloque `API_DOCS=true` no `.env` e abra `/docs` (só em desenvolvimento).
