SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=1;

CREATE DATABASE IF NOT EXISTS sigma_jogos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sigma_jogos;

CREATE TABLE IF NOT EXISTS jogos (
  id_jogo        TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo         VARCHAR(20) NOT NULL,
  nome           VARCHAR(60) NOT NULL,
  id_disciplina  TINYINT UNSIGNED NOT NULL,
  xp_por_vitoria SMALLINT UNSIGNED NULL,
  xp_por_acerto  SMALLINT UNSIGNED NULL,
  erros_max      TINYINT UNSIGNED NULL,
  tempo_limite_s SMALLINT UNSIGNED NULL,
  PRIMARY KEY (id_jogo),
  UNIQUE KEY uq_jogos_codigo (codigo),
  CONSTRAINT fk_jogos_disc FOREIGN KEY (id_disciplina) REFERENCES sigma_questoes.disciplinas (id_disciplina)
) ENGINE=InnoDB COMMENT='As regras ficam aqui: mudar o tempo ou o XP não exige mexer no código';

CREATE TABLE IF NOT EXISTS forca_palavras (
  id_palavra SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  palavra    VARCHAR(40)  NOT NULL COMMENT 'minúsculas, sem acento, só a-z',
  dica       VARCHAR(200) NOT NULL,
  ativo      TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (id_palavra),
  UNIQUE KEY uq_forca_palavra (palavra)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS partidas (
  id_partida   BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_usuario   BIGINT UNSIGNED NOT NULL,
  id_jogo      TINYINT UNSIGNED NOT NULL,
  id_palavra   SMALLINT UNSIGNED NULL COMMENT 'só na Forca',
  status       ENUM('andamento','concluida','abandonada') NOT NULL DEFAULT 'andamento',
  resultado    ENUM('vitoria','derrota','tempo_esgotado') NULL,
  pontuacao    INT UNSIGNED NOT NULL DEFAULT 0,
  erros        TINYINT UNSIGNED NOT NULL DEFAULT 0,
  sequencia    SMALLINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'acertos seguidos na Corrida (combo)',
  equacao_atual VARCHAR(40) NULL,
  x_atual      SMALLINT NULL,
  xp_ganho     INT UNSIGNED NOT NULL DEFAULT 0,
  iniciada_em  DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  finalizada_em DATETIME(3) NULL,
  PRIMARY KEY (id_partida),
  KEY ix_partidas_usuario (id_usuario, id_jogo, status),
  CONSTRAINT fk_part_usuario FOREIGN KEY (id_usuario) REFERENCES sigma_usuarios.usuarios (id_usuario) ON DELETE CASCADE,
  CONSTRAINT fk_part_jogo    FOREIGN KEY (id_jogo)    REFERENCES jogos (id_jogo),
  CONSTRAINT fk_part_palavra FOREIGN KEY (id_palavra) REFERENCES forca_palavras (id_palavra)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS forca_tentativas (
  id_tentativa BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_partida   BIGINT UNSIGNED NOT NULL,
  letra        CHAR(1) NOT NULL,
  acertou      TINYINT(1) NOT NULL,
  tentada_em   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_tentativa),
  UNIQUE KEY uq_forca_letra (id_partida, letra),
  CONSTRAINT fk_ft_partida FOREIGN KEY (id_partida) REFERENCES partidas (id_partida) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS corrida_respostas (
  id_resposta  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_partida   BIGINT UNSIGNED NOT NULL,
  ordem        SMALLINT UNSIGNED NOT NULL,
  equacao      VARCHAR(40) NOT NULL,
  x_correto    SMALLINT NOT NULL,
  resposta_dada DECIMAL(10,3) NULL,
  acertou      TINYINT(1) NOT NULL,
  respondida_em DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id_resposta),
  UNIQUE KEY uq_corrida_ordem (id_partida, ordem),
  CONSTRAINT fk_cr_partida FOREIGN KEY (id_partida) REFERENCES partidas (id_partida) ON DELETE CASCADE
) ENGINE=InnoDB;

INSERT INTO jogos (codigo,nome,id_disciplina,xp_por_vitoria,xp_por_acerto,erros_max,tempo_limite_s) VALUES
('forca','Forca da gramática',(SELECT id_disciplina FROM sigma_questoes.disciplinas WHERE codigo='pt'),25,NULL,6,NULL),
('corrida','Corrida das equações',(SELECT id_disciplina FROM sigma_questoes.disciplinas WHERE codigo='mat'),NULL,5,NULL,40)
ON DUPLICATE KEY UPDATE nome=VALUES(nome), xp_por_vitoria=VALUES(xp_por_vitoria), xp_por_acerto=VALUES(xp_por_acerto), erros_max=VALUES(erros_max), tempo_limite_s=VALUES(tempo_limite_s);

INSERT INTO forca_palavras (palavra,dica) VALUES
('ortografia','Escrita correta das palavras'),
('pronome','Substitui ou acompanha o substantivo'),
('crase','Fusão da preposição a com o artigo a'),
('sintaxe','Estuda a estrutura da frase'),
('sujeito','Termo sobre o qual se declara algo'),
('adjetivo','Caracteriza o substantivo'),
('predicado','Parte da oração que declara algo sobre o sujeito')
ON DUPLICATE KEY UPDATE dica=VALUES(dica);
