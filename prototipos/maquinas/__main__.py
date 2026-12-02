"""Entrada de linha de comando da bancada de máquinas da Fazenda Alto."""

import argparse
import json

from .modelo import simular


def main():
    parser = argparse.ArgumentParser(description="Simula as máquinas do ciclo do milho.")
    parser.add_argument("--seed", type=int, default=42, help="Semente do cenário simulado (padrão: 42).")
    parser.add_argument("--json", action="store_true", help="Emite resumo e telemetria em JSON.")
    parser.add_argument(
        "--autorizar-pulverizacao", action="store_true",
        help="Inclui uma passagem de pulverização fictícia, sem produtos ou doses.",
    )
    args = parser.parse_args()
    resultado = simular(args.seed, autorizar_pulverizacao=args.autorizar_pulverizacao)
    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return

    for registro in resultado["eventos"]:
        detalhes = ", ".join(
            f"{chave.replace('_', ' ')}={valor}" for chave, valor in registro["detalhes"].items()
        )
        print(f"Dia {registro['dia']:03d} | {registro['maquina']} | {registro['evento']} | {detalhes}")

    resumo = resultado["resumo"]
    print(
        f"\nTalhão {resumo['talhao']} | {resumo['area_ha']:g} ha | "
        f"{resumo['dias_simulados']} dias | cenário {resumo['semente']}"
    )
    print(
        f"Milho simulado: {resumo['milho_colhido_kg']:g} kg colhidos, "
        f"{resumo['milho_armazenado_kg']:g} kg armazenados em {resumo['viagens']} viagens. "
        f"Combustível estimado: {resumo['combustivel_l']:g} L."
    )


if __name__ == "__main__":
    main()
