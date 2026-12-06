-- Estrutura do app de gestão. Dados fictícios ficam em arquivo separado.
CREATE TABLE insumo (
  codigo VARCHAR(24) PRIMARY KEY,
  nome VARCHAR(100) NOT NULL,
  unidade ENUM('kg','L','un') NOT NULL,
  saldo DECIMAL(12,3) NOT NULL CHECK (saldo >= 0),
  minimo DECIMAL(12,3) NOT NULL CHECK (minimo >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE movimento_estoque (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  insumo VARCHAR(24) NOT NULL REFERENCES insumo(codigo),
  tipo ENUM('entrada','saida') NOT NULL,
  quantidade DECIMAL(12,3) NOT NULL CHECK (quantidade > 0),
  saldo_apos DECIMAL(12,3) NOT NULL CHECK (saldo_apos >= 0),
  registrado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (insumo) REFERENCES insumo(codigo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE talhao (
  codigo VARCHAR(24) PRIMARY KEY,
  area_ha DECIMAL(8,2) NOT NULL CHECK (area_ha > 0),
  cultura_atual VARCHAR(100) NOT NULL,
  solo_revisado BOOLEAN NOT NULL DEFAULT FALSE CHECK (solo_revisado IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE candidato_safra (
  talhao VARCHAR(24) NOT NULL,
  ciclo VARCHAR(32) NOT NULL,
  cultura VARCHAR(100) NOT NULL,
  janela BOOLEAN CHECK (janela IN (0,1)),
  agua BOOLEAN CHECK (agua IN (0,1)),
  rotacao BOOLEAN CHECK (rotacao IN (0,1)),
  PRIMARY KEY (talhao, ciclo, cultura),
  FOREIGN KEY (talhao) REFERENCES talhao(codigo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE VIEW bi_estoque AS
SELECT codigo, nome, unidade, saldo, minimo, saldo <= minimo AS abaixo_ou_no_minimo
FROM insumo;

CREATE VIEW bi_movimento_estoque AS
SELECT id, insumo, tipo, quantidade, saldo_apos, registrado_em
FROM movimento_estoque;

CREATE VIEW bi_candidatos_safra AS
SELECT c.talhao, c.ciclo, c.cultura, t.area_ha, t.cultura_atual,
       t.solo_revisado, c.janela, c.agua, c.rotacao
FROM candidato_safra c JOIN talhao t ON t.codigo = c.talhao;
