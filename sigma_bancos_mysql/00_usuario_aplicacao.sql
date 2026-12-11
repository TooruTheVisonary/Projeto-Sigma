CREATE USER IF NOT EXISTS 'sigma_app'@'localhost' IDENTIFIED BY 'TROQUE_ESTA_SENHA';
GRANT SELECT, INSERT, UPDATE, DELETE ON sigma_usuarios.* TO 'sigma_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sigma_questoes.* TO 'sigma_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON sigma_jogos.*    TO 'sigma_app'@'localhost';
FLUSH PRIVILEGES;
