-- Somente demonstração: pontos fictícios nos arredores de Botucatu.
-- A reimportação não altera registros já existentes.
INSERT INTO analise_solo (codigo_amostra, talhao_id, coletada_em, ph, longitude, latitude, origem)
SELECT d.codigo, t.codigo, '2026-12-10', d.ph, d.longitude, d.latitude, 'simulada'
FROM (
    SELECT 'DEMO-SOLO-A01' AS codigo, 'A' AS talhao, 4.90 AS ph,
           -48.411018 AS longitude, -22.815321 AS latitude
    UNION ALL SELECT 'DEMO-SOLO-B01', 'B', 5.60, -48.407782, -22.817262
    UNION ALL SELECT 'DEMO-SOLO-C01', 'C', 6.20, -48.405479, -22.818764
) d
JOIN talhao t ON t.codigo = d.talhao
LEFT JOIN analise_solo existente ON existente.codigo_amostra = d.codigo
WHERE existente.codigo_amostra IS NULL;
