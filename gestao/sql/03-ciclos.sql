-- Migração única para bancos inicializados com 01-schema.sql.
-- O nome pode ficar nulo nos registros legados; o app mostra "Talhão <código>".
ALTER TABLE talhao ADD COLUMN nome VARCHAR(100) NULL;

CREATE TABLE ciclo_safra (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  talhao VARCHAR(24) NOT NULL,
  cultura VARCHAR(100) NOT NULL,
  plantio DATE NOT NULL,
  encerramento DATE NULL,
  -- NULL nos ciclos fechados permite vários históricos, mas só um ativo por talhão.
  talhao_ativo VARCHAR(24) GENERATED ALWAYS AS
    (CASE WHEN encerramento IS NULL THEN talhao ELSE NULL END) STORED,
  UNIQUE KEY ciclo_safra_um_ativo (talhao_ativo),
  KEY ciclo_safra_historico (talhao, id),
  CONSTRAINT ciclo_safra_talhao_fk FOREIGN KEY (talhao) REFERENCES talhao(codigo),
  CONSTRAINT ciclo_safra_datas CHECK (encerramento IS NULL OR encerramento >= plantio)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
