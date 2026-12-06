-- Somente ambiente de demonstração. Não importar no banco de um cliente.
INSERT INTO insumo VALUES
 ('SEM-MILHO','Sementes de milho','kg',65,25), ('DIESEL','Diesel','L',350,100),
 ('COBERTURA','Sementes de cobertura','kg',12,20);
INSERT INTO talhao VALUES
 ('A',4.00,'Milho',1), ('B',3.20,'Cobertura',0), ('C',2.50,'Em recuperação',0);
INSERT INTO candidato_safra VALUES
 ('A','proximo','Soja',NULL,1,1), ('A','proximo','Milho',1,1,0),
 ('B','proximo','Feijão',NULL,NULL,1),
 ('C','proximo','Cobertura em faixa piloto',1,1,1);
