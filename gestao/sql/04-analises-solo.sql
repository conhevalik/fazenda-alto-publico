-- Migração aditiva do módulo de solo. Não altera estoque nem talhões.
CREATE TABLE IF NOT EXISTS analise_solo (
  codigo_amostra VARCHAR(32) PRIMARY KEY,
  talhao_id VARCHAR(24) NOT NULL,
  coletada_em DATE NOT NULL,
  ph DECIMAL(4,2) NOT NULL,
  longitude DECIMAL(9,6) NOT NULL,
  latitude DECIMAL(8,6) NOT NULL,
  origem ENUM('simulada','real') NOT NULL,
  INDEX analise_solo_talhao_data (talhao_id, coletada_em),
  CONSTRAINT analise_solo_talhao_fk FOREIGN KEY (talhao_id) REFERENCES talhao(codigo),
  CONSTRAINT analise_solo_ph CHECK (ph BETWEEN 0 AND 14),
  CONSTRAINT analise_solo_longitude CHECK (longitude BETWEEN -180 AND 180),
  CONSTRAINT analise_solo_latitude CHECK (latitude BETWEEN -90 AND 90)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
