import unittest

from prototipos.maquinas.modelo import simular


class MaquinasTest(unittest.TestCase):
    def test_mesma_semente_reproduz_cenario(self):
        self.assertEqual(simular(42), simular(42))

    def test_pulverizacao_depende_da_autorizacao_do_cenario(self):
        for autorizada in (False, True):
            with self.subTest(autorizada=autorizada):
                resultado = simular(42, autorizar_pulverizacao=autorizada)
                ordens = [
                    registro for registro in resultado["eventos"]
                    if registro["maquina"] == "Pulverizador" and registro["evento"] == "ordem"
                ]
                self.assertEqual(len(ordens), int(autorizada))

    def test_safra_entrega_o_milho_colhido_ao_armazem(self):
        for semente in (0, 1, 42, 73):
            with self.subTest(semente=semente):
                resultado = simular(semente)
                resumo = resultado["resumo"]
                self.assertGreater(resumo["milho_colhido_kg"], 0)
                self.assertGreater(resumo["combustivel_l"], 0)
                self.assertAlmostEqual(
                    resumo["milho_colhido_kg"], resumo["milho_armazenado_kg"], places=2
                )
                self.assertEqual(
                    resumo["viagens"],
                    sum(registro["evento"] == "entrega" for registro in resultado["eventos"]),
                )


if __name__ == "__main__":
    unittest.main()
