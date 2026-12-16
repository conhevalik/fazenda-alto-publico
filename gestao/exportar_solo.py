"""Exporta as amostras simuladas do MySQL para o QGIS."""
import argparse
import csv
import json
import os
from pathlib import Path

from .repositorios import RepositorioMySQL


CAMPOS = (
    "codigo_amostra", "talhao_id", "talhao", "coletada_em",
    "ph", "longitude", "latitude", "origem",
)


def exportar_amostras(amostras, csv_destino, geojson_destino):
    """CSV tabular e GeoJSON de pontos em WGS 84, com longitude primeiro."""
    linhas = list(amostras)
    with csv_destino.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(CAMPOS)
        escritor.writerows(linhas)

    feicoes = []
    for codigo, talhao_id, nome, data, ph, longitude, latitude, origem in linhas:
        feicoes.append({
            "type": "Feature",
            "id": codigo,
            "geometry": {
                "type": "Point",
                "coordinates": [float(longitude), float(latitude)],
            },
            "properties": {
                "codigo_amostra": codigo, "talhao_id": talhao_id, "talhao": nome,
                "coletada_em": data.isoformat(), "ph": float(ph), "origem": origem,
            },
        })
    geojson_destino.write_text(
        json.dumps({"type": "FeatureCollection", "features": feicoes},
                   ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return len(linhas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path, help="pasta existente para gravar os arquivos")
    args = parser.parse_args()
    if not args.pasta.is_dir():
        parser.error("informe uma pasta existente")
    if not os.environ.get("FAZENDA_DB_PASSWORD"):
        parser.error("defina FAZENDA_DB_PASSWORD no terminal, sem pôr a senha no código")
    repo = RepositorioMySQL.do_ambiente()
    csv_destino = args.pasta / "analises_solo_demo.csv"
    geojson_destino = args.pasta / "analises_solo_demo.geojson"
    total = exportar_amostras(repo.amostras_solo_simuladas(), csv_destino, geojson_destino)
    print(f"{total} amostra(s) exportada(s): {csv_destino} e {geojson_destino}")


if __name__ == "__main__":
    main()
