import unittest

from prototipos.maquinas.monitoramento import montar_monitoramento


class MonitoramentoTest(unittest.TestCase):
    def test_reproduz_os_totais_do_cenario_de_referencia(self):
        etapas = montar_monitoramento()["etapas"]
        primeiro, ultimo = etapas[0], etapas[-1]
        self.assertEqual(primeiro["tipo"], "inicio")
        self.assertEqual(primeiro["colhido_kg"], 0)
        self.assertEqual(ultimo["tipo"], "fim")
        self.assertEqual(ultimo["colhido_kg"], 32072)
        self.assertEqual(ultimo["armazenado_kg"], 32072)
        self.assertEqual(ultimo["viagens"], 5)
        self.assertEqual(ultimo["espera_min"], 120.5)

    def test_descarga_nao_duplica_peso_e_espera_so_avanca_nos_eventos_de_espera(self):
        etapas = montar_monitoramento()["etapas"]
        for anterior, etapa in zip(etapas, etapas[1:]):
            with self.subTest(descricao=etapa["descricao"]):
                self.assertLessEqual(etapa["armazenado_kg"], etapa["colhido_kg"])
                if etapa["tipo"] == "descarga":
                    self.assertEqual(etapa["colhido_kg"], anterior["colhido_kg"])
                    self.assertEqual(etapa["armazenado_kg"], anterior["armazenado_kg"])
                self.assertEqual(
                    etapa["espera_min"] > anterior["espera_min"], etapa["tipo"] == "espera"
                )
