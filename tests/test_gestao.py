import unittest
from decimal import Decimal as D

from gestao.dominio import Candidato, PlanejadorSafra, Talhao, quantidade_de_movimento
from gestao.maquete import RepositorioMaquete
from gestao.repositorios import RepositorioDemo


class GestaoTest(unittest.TestCase):
    def test_saldo_alerta_e_saida_impossivel(self):
        r = RepositorioDemo()
        r.movimentar("COBERTURA", "entrada", "8,000")
        item = next(i for i in r.estoque() if i.codigo == "COBERTURA")
        self.assertEqual(item.saldo, D("20"))
        self.assertTrue(item.baixo)
        with self.assertRaisesRegex(ValueError, "Saldo insuficiente"):
            r.movimentar("COBERTURA", "saida", "21")
        self.assertEqual(next(i.saldo for i in r.estoque() if i.codigo == "COBERTURA"), D("20"))

    def test_quantidade_invalida(self):
        for ruim in ("NaN", "Inf", "0", "-1", "0,0001", "texto"):
            with self.subTest(ruim=ruim), self.assertRaises(ValueError):
                quantidade_de_movimento(ruim)

    def test_triagem_nao_confunde_ausencia_com_restricao(self):
        p = PlanejadorSafra()
        talhao = Talhao("A", D("4"), "Milho", True)
        restricao = p.avaliar(talhao, Candidato("A", "Milho", None, True, False))
        self.assertEqual(restricao.estado, "Com restrição")
        self.assertIn("A confirmar: Janela de plantio", restricao.motivos)
        self.assertEqual(p.avaliar(talhao, Candidato("A", "Soja", None, True, True)).estado,
                         "Dados pendentes")
        self.assertEqual(p.avaliar(talhao, Candidato("A", "Soja", True, True, True)).estado,
                         "Para revisão técnica")

    def test_adaptador_le_estoque_e_colheita_sem_escrever(self):
        dados = {
            "/painel/power-bi.csv": ("grupo,entidade,indicador,valor,unidade\n"
                "Estoque,Diesel,Estoque disponível,306,L\n"
                "Estoque,Diesel,Estoque mínimo,100,L\n").encode("utf-8-sig"),
            "/api/colheita": b'{"talhao":"A","etapas":[{"armazenado_kg":0},{"armazenado_kg":32072}]}',
        }
        r = RepositorioMaquete(dados.__getitem__)
        self.assertEqual(r.estoque()[0].saldo, D("306"))
        self.assertEqual(r.colheita()[1]["armazenado_kg"], 32072)
        with self.assertRaisesRegex(ValueError, "modo maquete"):
            r.movimentar("Diesel", "saida", "5")
