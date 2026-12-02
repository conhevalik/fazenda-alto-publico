import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from prototipos.maquinas.plantio import Plantio


class PlantioTest(unittest.TestCase):
    def setUp(self):
        self.plantio = Plantio()

    def comandar(self, acao):
        self.plantio.comandar(acao, self.plantio.retrato()["versao"])
        return self.plantio.retrato()

    def assert_saldos_conservados(self, inicial, atual):
        for deposito, maquina, consumo in (
            ("sementes_deposito_kg", "sementes_kg", "sementes_consumidas_kg"),
            ("diesel_deposito_l", "diesel_l", "diesel_consumido_l"),
        ):
            with self.subTest(insumo=maquina):
                self.assertAlmostEqual(
                    atual[deposito] + atual[maquina] + atual[consumo],
                    inicial[deposito] + inicial[maquina] + inicial[consumo],
                    places=2,
                )
                self.assertGreaterEqual(atual[deposito], 0)
                self.assertGreaterEqual(atual[maquina], 0)

    def test_abastece_e_planta_quatro_hectares_com_saldos_conservados(self):
        inicial = self.plantio.retrato()
        self.assertEqual(inicial["area_ha"], 0)
        self.assertEqual(inicial["meta_ha"], 4)
        abastecido = self.comandar("abastecer")
        self.assertEqual(abastecido["area_ha"], 0)
        for deposito, maquina in (
            ("sementes_deposito_kg", "sementes_kg"),
            ("diesel_deposito_l", "diesel_l"),
        ):
            self.assertLess(abastecido[deposito], inicial[deposito])
            self.assertGreater(abastecido[maquina], inicial[maquina])
        self.assertLessEqual(abastecido["diesel_l"], 140)
        self.assert_saldos_conservados(inicial, abastecido)

        anterior = abastecido
        for area in range(1, 5):
            atual = self.comandar("plantar")
            self.assertEqual(atual["area_ha"], area)
            self.assertLess(atual["sementes_kg"], anterior["sementes_kg"])
            self.assertLess(atual["diesel_l"], anterior["diesel_l"])
            self.assertEqual(atual["sementes_deposito_kg"], abastecido["sementes_deposito_kg"])
            self.assertEqual(atual["diesel_deposito_l"], abastecido["diesel_deposito_l"])
            self.assert_saldos_conservados(inicial, atual)
            anterior = atual

        self.assertEqual(atual["area_ha"], atual["meta_ha"])
        self.assertGreaterEqual(len(atual["historico"]), len(inicial["historico"]) + 5)
        with self.assertRaises(ValueError):
            self.comandar("plantar")
        self.assertEqual(self.plantio.retrato(), atual)

    def test_falta_de_insumo_preserva_saldos_area_e_historico(self):
        for _ in range(4):
            anterior = self.plantio.retrato()
            try:
                self.comandar("plantar")
            except ValueError:
                self.assertLess(anterior["area_ha"], anterior["meta_ha"])
                self.assertEqual(self.plantio.retrato(), anterior)
                break
        else:
            self.fail("A carga inicial deveria exigir abastecimento antes de concluir o talhão.")

        self.comandar("abastecer")
        atual = self.comandar("plantar")
        self.assertEqual(atual["area_ha"], anterior["area_ha"] + 1)

    def test_comandos_simultaneos_com_a_mesma_versao_avancam_uma_vez(self):
        abastecido = self.comandar("abastecer")
        barreira = Barrier(2, timeout=5)

        def plantar():
            barreira.wait()
            try:
                self.plantio.comandar("plantar", abastecido["versao"])
            except ValueError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(lambda _: plantar(), range(2)))

        self.assertCountEqual(resultados, [True, False])
        atual = self.plantio.retrato()
        self.assertEqual(atual["area_ha"], 1)
        with self.assertRaises(ValueError):
            self.plantio.comandar("plantar", abastecido["versao"])
        self.assertEqual(self.plantio.retrato(), atual)


if __name__ == "__main__":
    unittest.main()
