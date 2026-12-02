import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from prototipos.painel.estoque import Estoque


class EstoqueTest(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / "estoque.sqlite3"
        self.estoque = Estoque(self.caminho)

    def saldo(self, estoque=None):
        estoque = self.estoque if estoque is None else estoque
        return next(
            item["quantidade"]
            for item in estoque.retrato()["itens"]
            if item["insumo"] == "Sementes de milho"
        )

    def registrar(self, tipo, quantidade, chave, estoque=None):
        estoque = self.estoque if estoque is None else estoque
        return estoque.registrar(
            tipo, "Sementes de milho", quantidade, "Operadora de teste",
            "Registro de teste", "LOTE-01", chave,
        )

    def test_movimentacoes_e_historico_persistem_ao_reabrir(self):
        inicial = self.saldo()
        self.assertTrue(self.registrar("entrada", "10,125", "entrada"))
        self.assertTrue(self.registrar("saida", "2.010", "saida"))
        self.assertEqual(Decimal(str(self.saldo())), Decimal(str(inicial)) + Decimal("8.115"))
        self.assertTrue(self.registrar("ajuste", "42,001", "contagem"))

        reaberto = Estoque(self.caminho)
        self.assertEqual(self.saldo(reaberto), 42.001)
        historico = reaberto.retrato()["historico"]
        entrada, = (
            evento for evento in historico
            if evento["tipo"] == "entrada" and evento["referencia"] == "Registro de teste"
        )
        self.assertEqual(entrada["quantidade"], 10.125)
        self.assertEqual(entrada["operador"], "Operadora de teste")
        self.assertEqual(entrada["lote"], "LOTE-01")

    def test_reenvio_e_erros_preservam_saldo_e_historico(self):
        self.assertTrue(self.registrar("entrada", "1", "mesma-chave"))
        self.estoque = Estoque(self.caminho)
        antes = self.estoque.retrato()
        self.assertFalse(self.registrar("entrada", "1", "mesma-chave"))
        for tipo, quantidade, chave in (
            ("entrada", "2", "mesma-chave"),
            ("saida", "99999", "saida-excessiva"),
            ("entrada", "0.0001", "fracao-invalida"),
        ):
            with self.subTest(tipo=tipo, quantidade=quantidade):
                with self.assertRaises(ValueError):
                    self.registrar(tipo, quantidade, chave)
        self.assertEqual(self.estoque.retrato(), antes)

    def test_erro_na_transacao_reverte_baixa_do_plantio(self):
        antes = self.estoque.retrato()
        with self.assertRaisesRegex(RuntimeError, "falha ao gravar o plantio"):
            with self.estoque.transacao() as conexao:
                self.estoque.baixar_plantio(conexao, "Sementes de milho", 1250, "Talhão A")
                raise RuntimeError("falha ao gravar o plantio")
        self.assertEqual(Estoque(self.caminho).retrato(), antes)

    def test_duas_retiradas_concorrentes_nao_usam_o_mesmo_saldo(self):
        inicial = self.saldo()
        segunda_conexao = Estoque(self.caminho)
        partida = Barrier(2, timeout=5)

        def retirar(chave, estoque):
            partida.wait()
            try:
                self.registrar("saida", str(inicial), chave, estoque)
            except ValueError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=2) as executor:
            primeira = executor.submit(retirar, "retirada-1", self.estoque)
            segunda = executor.submit(retirar, "retirada-2", segunda_conexao)
            self.assertCountEqual([primeira.result(), segunda.result()], [True, False])
        self.assertEqual(self.saldo(), 0)
