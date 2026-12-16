import csv
import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from gestao.exportar_solo import exportar_amostras


class ExportarSoloTest(unittest.TestCase):
    def test_exporta_valores_e_mantem_longitude_antes_da_latitude(self):
        linha = ("DEMO-A", "A", "Talhão A", date(2026, 12, 10),
                 Decimal("4.90"), Decimal("-48.448600"), Decimal("-22.899900"), "simulada")
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, geo_path = Path(tmp) / "solo.csv", Path(tmp) / "solo.geojson"
            self.assertEqual(exportar_amostras([linha], csv_path, geo_path), 1)
            with csv_path.open(encoding="utf-8", newline="") as f:
                dado, = list(csv.DictReader(f))
            self.assertEqual((dado["talhao_id"], dado["ph"]), ("A", "4.90"))
            feicao, = json.loads(geo_path.read_text(encoding="utf-8"))["features"]
            self.assertEqual(feicao["geometry"]["coordinates"], [-48.4486, -22.8999])
            self.assertEqual(feicao["properties"]["coletada_em"], "2026-12-10")
            self.assertEqual(feicao["properties"]["ph"], 4.9)
            self.assertEqual(feicao["properties"]["origem"], "simulada")

    def test_sem_amostras_ainda_cria_cabecalho_e_colecao_vazia(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, geo_path = Path(tmp) / "solo.csv", Path(tmp) / "solo.geojson"
            self.assertEqual(exportar_amostras([], csv_path, geo_path), 0)
            self.assertTrue(csv_path.read_text().startswith("codigo_amostra,talhao_id,"))
            self.assertEqual(json.loads(geo_path.read_text())["features"], [])
