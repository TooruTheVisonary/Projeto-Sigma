SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=1;

CREATE DATABASE IF NOT EXISTS sigma_questoes CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sigma_questoes;

CREATE TABLE IF NOT EXISTS disciplinas (
  id_disciplina TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo        VARCHAR(10) NOT NULL,
  nome          VARCHAR(40) NOT NULL,
  icone         VARCHAR(8)  NOT NULL,
  PRIMARY KEY (id_disciplina),
  UNIQUE KEY uq_disciplinas_codigo (codigo)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS niveis (
  id_nivel TINYINT UNSIGNED NOT NULL,
  codigo   VARCHAR(10) NOT NULL,
  nome     VARCHAR(20) NOT NULL,
  PRIMARY KEY (id_nivel),
  UNIQUE KEY uq_niveis_codigo (codigo)
) ENGINE=InnoDB COMMENT='0 = teste inicial; 1 a 3 = trilha (fácil, média, difícil)';

CREATE TABLE IF NOT EXISTS assuntos (
  id_assunto      SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo          VARCHAR(10)  NOT NULL,
  id_disciplina   TINYINT UNSIGNED NOT NULL,
  nome            VARCHAR(80)  NOT NULL,
  competencia_enem VARCHAR(160) NULL,
  no_diagnostico  TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '1 = entra no teste inicial e tem trilha',
  ordem           SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (id_assunto),
  UNIQUE KEY uq_assuntos_codigo (codigo),
  KEY ix_assuntos_disciplina (id_disciplina),
  CONSTRAINT fk_assuntos_disc FOREIGN KEY (id_disciplina) REFERENCES disciplinas (id_disciplina)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS questoes (
  id_questao BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_assunto SMALLINT UNSIGNED NOT NULL,
  id_nivel   TINYINT UNSIGNED  NOT NULL,
  enunciado  TEXT NOT NULL,
  explicacao TEXT NOT NULL,
  ativo      TINYINT(1) NOT NULL DEFAULT 1,
  criado_em  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_questao),
  KEY ix_questoes_busca (id_assunto, id_nivel, ativo),
  CONSTRAINT fk_questoes_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto),
  CONSTRAINT fk_questoes_nivel   FOREIGN KEY (id_nivel)   REFERENCES niveis (id_nivel)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS alternativas (
  id_alternativa BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_questao     BIGINT UNSIGNED NOT NULL,
  texto          VARCHAR(300) NOT NULL,
  correta        TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'cada questão deve ter exatamente 1 alternativa correta',
  PRIMARY KEY (id_alternativa),
  KEY ix_alternativas_questao (id_questao),
  CONSTRAINT fk_alt_questao FOREIGN KEY (id_questao) REFERENCES questoes (id_questao) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS geradores (
  id_gerador SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_assunto SMALLINT UNSIGNED NOT NULL,
  codigo     VARCHAR(40)  NOT NULL COMMENT 'nome da função geradora no código Python (app/geradores.py)',
  descricao  VARCHAR(160) NOT NULL,
  ativo      TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (id_gerador),
  UNIQUE KEY uq_geradores_codigo (codigo),
  KEY ix_geradores_assunto (id_assunto),
  CONSTRAINT fk_ger_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto)
) ENGINE=InnoDB COMMENT='Questões numéricas geradas na hora (usadas nos simulados)';

CREATE TABLE IF NOT EXISTS sessoes_questoes (
  id_sessao    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario   BIGINT UNSIGNED NOT NULL,
  tipo         ENUM('diagnostico','trilha','simulado') NOT NULL,
  id_assunto   SMALLINT UNSIGNED NULL COMMENT 'só para trilha',
  id_nivel     TINYINT UNSIGNED  NULL COMMENT 'só para trilha (1 a 3)',
  total        SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  acertos      SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  xp_ganho     INT UNSIGNED NOT NULL DEFAULT 0,
  status       ENUM('andamento','concluida','abandonada') NOT NULL DEFAULT 'andamento',
  iniciada_em  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finalizada_em DATETIME NULL,
  PRIMARY KEY (id_sessao),
  KEY ix_sessoes_usuario (id_usuario, tipo, status),
  CONSTRAINT fk_sq_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_sq_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto),
  CONSTRAINT fk_sq_nivel   FOREIGN KEY (id_nivel)   REFERENCES niveis (id_nivel)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessao_itens (
  id_item      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_sessao    BIGINT UNSIGNED NOT NULL,
  posicao      SMALLINT UNSIGNED NOT NULL,
  id_assunto   SMALLINT UNSIGNED NOT NULL,
  id_questao   BIGINT UNSIGNED NULL COMMENT 'NULL quando a questão foi gerada na hora',
  origem       ENUM('banco','gerada') NOT NULL DEFAULT 'banco',
  enunciado    TEXT NOT NULL,
  explicacao   TEXT NOT NULL,
  escolhida_pos TINYINT UNSIGNED NULL,
  acertou      TINYINT(1) NULL,
  respondida_em DATETIME NULL,
  PRIMARY KEY (id_item),
  UNIQUE KEY uq_item_posicao (id_sessao, posicao),
  KEY ix_item_assunto (id_assunto),
  CONSTRAINT fk_si_sessao  FOREIGN KEY (id_sessao)  REFERENCES sessoes_questoes (id_sessao) ON DELETE CASCADE,
  CONSTRAINT fk_si_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto),
  CONSTRAINT fk_si_questao FOREIGN KEY (id_questao) REFERENCES questoes (id_questao) ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='Cópia fiel do que o aluno viu; a resposta certa só sai do servidor depois de responder';

CREATE TABLE IF NOT EXISTS sessao_alternativas (
  id_item  BIGINT UNSIGNED NOT NULL,
  posicao  TINYINT UNSIGNED NOT NULL,
  texto    VARCHAR(300) NOT NULL,
  correta  TINYINT(1) NOT NULL DEFAULT 0,
  PRIMARY KEY (id_item, posicao),
  CONSTRAINT fk_sa_item FOREIGN KEY (id_item) REFERENCES sessao_itens (id_item) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS estatisticas_disciplina (
  id_usuario     BIGINT UNSIGNED NOT NULL,
  id_disciplina  TINYINT UNSIGNED NOT NULL,
  questoes_respondidas INT UNSIGNED NOT NULL DEFAULT 0,
  acertos        INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (id_usuario, id_disciplina),
  CONSTRAINT fk_ed_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_ed_disc    FOREIGN KEY (id_disciplina) REFERENCES disciplinas (id_disciplina),
  CONSTRAINT ck_ed_acertos CHECK (acertos <= questoes_respondidas)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS diagnostico_resultados (
  id_usuario      BIGINT UNSIGNED NOT NULL,
  id_assunto      SMALLINT UNSIGNED NOT NULL,
  acertos         TINYINT UNSIGNED NOT NULL,
  precisa_reforco TINYINT(1) NOT NULL,
  id_sessao       BIGINT UNSIGNED NULL,
  PRIMARY KEY (id_usuario, id_assunto),
  CONSTRAINT fk_dr_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_dr_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto),
  CONSTRAINT fk_dr_sessao  FOREIGN KEY (id_sessao)  REFERENCES sessoes_questoes (id_sessao) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS trilha_progresso (
  id_usuario   BIGINT UNSIGNED NOT NULL,
  id_assunto   SMALLINT UNSIGNED NOT NULL,
  id_nivel     TINYINT UNSIGNED NOT NULL,
  melhor_pct   TINYINT UNSIGNED NOT NULL DEFAULT 0,
  concluido_em DATETIME NULL COMMENT 'preenchido quando melhor_pct chega a 50 ou mais',
  PRIMARY KEY (id_usuario, id_assunto, id_nivel),
  CONSTRAINT fk_tp_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_tp_assunto FOREIGN KEY (id_assunto) REFERENCES assuntos (id_assunto),
  CONSTRAINT fk_tp_nivel   FOREIGN KEY (id_nivel)   REFERENCES niveis (id_nivel),
  CONSTRAINT ck_tp_pct CHECK (melhor_pct <= 100 AND id_nivel BETWEEN 1 AND 3)
) ENGINE=InnoDB;


CREATE TABLE IF NOT EXISTS competencias_redacao (
  id_competencia TINYINT UNSIGNED NOT NULL,
  codigo    CHAR(2) NOT NULL,
  nome      VARCHAR(60) NOT NULL,
  descricao VARCHAR(200) NOT NULL,
  PRIMARY KEY (id_competencia),
  UNIQUE KEY uq_comp_codigo (codigo)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS temas_redacao (
  id_tema SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  titulo  VARCHAR(300) NOT NULL,
  ativo   TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (id_tema)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS redacoes (
  id_redacao BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario BIGINT UNSIGNED NOT NULL,
  tema       VARCHAR(300) NOT NULL,
  texto      TEXT NOT NULL,
  palavras   INT UNSIGNED NOT NULL DEFAULT 0,
  analise    JSON NOT NULL COMMENT 'pré-análise automática de estrutura (não é nota)',
  criada_em  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_redacao),
  KEY ix_redacoes_usuario (id_usuario, criada_em),
  CONSTRAINT fk_red_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS redacao_avaliacoes (
  id_redacao  BIGINT UNSIGNED NOT NULL,
  c1 SMALLINT UNSIGNED NOT NULL, c2 SMALLINT UNSIGNED NOT NULL, c3 SMALLINT UNSIGNED NOT NULL,
  c4 SMALLINT UNSIGNED NOT NULL, c5 SMALLINT UNSIGNED NOT NULL,
  nota_total  SMALLINT UNSIGNED GENERATED ALWAYS AS (c1 + c2 + c3 + c4 + c5) STORED,
  comentario  TEXT NOT NULL,
  avaliada_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id_redacao),
  CONSTRAINT fk_ra_redacao FOREIGN KEY (id_redacao) REFERENCES redacoes (id_redacao) ON DELETE CASCADE,
  CONSTRAINT ck_ra_notas CHECK (
    c1 IN (0,40,80,120,160,200) AND c2 IN (0,40,80,120,160,200) AND c3 IN (0,40,80,120,160,200)
    AND c4 IN (0,40,80,120,160,200) AND c5 IN (0,40,80,120,160,200))
) ENGINE=InnoDB;
