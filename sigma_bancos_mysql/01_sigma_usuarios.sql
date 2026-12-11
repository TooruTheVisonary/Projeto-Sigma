SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=1;

CREATE DATABASE IF NOT EXISTS sigma_usuarios CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sigma_usuarios;

CREATE TABLE IF NOT EXISTS usuarios (
  id_usuario     BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome           VARCHAR(120)  NOT NULL,
  email          VARCHAR(254)  NOT NULL,
  senha_hash     VARCHAR(255)  NOT NULL COMMENT 'Argon2id, gerado pela aplicação',
  xp_total       INT UNSIGNED  NOT NULL DEFAULT 0,
  nivel          INT UNSIGNED  GENERATED ALWAYS AS ((xp_total DIV 100) + 1) STORED,
  ativo          TINYINT(1)    NOT NULL DEFAULT 1,
  criado_em      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  atualizado_em  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario),
  UNIQUE KEY uq_usuarios_email (email),
  CONSTRAINT ck_usuarios_nome CHECK (CHAR_LENGTH(TRIM(nome)) > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessoes (
  id_sessao    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario   BIGINT UNSIGNED NOT NULL,
  token_hash   CHAR(64)    NOT NULL COMMENT 'SHA-256 do token do cookie; o token em si nunca é guardado',
  criada_em    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  expira_em    DATETIME    NOT NULL,
  revogada_em  DATETIME    NULL,
  PRIMARY KEY (id_sessao),
  UNIQUE KEY uq_sessoes_token (token_hash),
  KEY ix_sessoes_usuario (id_usuario),
  CONSTRAINT fk_sessoes_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS configuracoes (
  id_usuario         BIGINT UNSIGNED NOT NULL,
  tema               ENUM('auto','light','dark') NOT NULL DEFAULT 'auto',
  som                TINYINT(1) NOT NULL DEFAULT 1,
  reduzir_movimento  TINYINT(1) NOT NULL DEFAULT 0,
  PRIMARY KEY (id_usuario),
  CONSTRAINT fk_config_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS medalhas (
  id_medalha  SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo      VARCHAR(30)  NOT NULL,
  nome        VARCHAR(60)  NOT NULL,
  descricao   VARCHAR(200) NOT NULL,
  icone       VARCHAR(16)  NOT NULL,
  PRIMARY KEY (id_medalha),
  UNIQUE KEY uq_medalhas_codigo (codigo)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS usuario_medalhas (
  id_usuario     BIGINT UNSIGNED   NOT NULL,
  id_medalha     SMALLINT UNSIGNED NOT NULL,
  conquistada_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario, id_medalha),
  CONSTRAINT fk_um_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_um_medalha FOREIGN KEY (id_medalha) REFERENCES medalhas (id_medalha) ON DELETE CASCADE
) ENGINE=InnoDB;

INSERT INTO medalhas (codigo, nome, descricao, icone) VALUES
('samambaia','Samambaia','Responda uma questão ou jogue.','🌿'),
('cardeal','Cardeal','Faça 10 acertos nas trilhas.','🐦'),
('coruja','Coruja','Conclua as trilhas de Português do seu plano.','🦉'),
('aranha','Aranha','Conclua as trilhas de Matemática do seu plano.','🕷️'),
('vaga-lume','Vaga-lume','Conclua seu primeiro jogo.','✨'),
('urso-negro','Urso-negro','Chegue ao nível 3.','🐻')
ON DUPLICATE KEY UPDATE nome=VALUES(nome), descricao=VALUES(descricao), icone=VALUES(icone);
