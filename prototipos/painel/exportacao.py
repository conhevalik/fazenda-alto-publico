"""Exporta a visão geral em formato longo para análise no Power BI."""

import csv
from io import StringIO


INDICADORES_TALHAO = (
    ("umidade_pct", "Umidade do solo", "%", "Irrigação simulada", "Talhão e leitura atual"),
    ("vess", "Nota VESS", "pontos", "Ficha visual simulada", "Talhão e amostragem"),
    ("ph", "pH (CaCl₂)", "pH", "Laudo simulado", "Talhão e amostra de 0–20 cm"),
    ("fosforo_mg_dm3", "Fósforo (resina)", "mg/dm³", "Laudo simulado", "Talhão e amostra de 0–20 cm"),
    ("potassio_mmolc_dm3", "Potássio", "mmolc/dm³", "Laudo simulado", "Talhão e amostra de 0–20 cm"),
    ("saturacao_bases_pct", "Saturação por bases", "%", "Laudo simulado", "Talhão e amostra de 0–20 cm"),
)
INDICADORES_COLHEITA = (
    ("colhido_kg", "Milho colhido", "kg"),
    ("armazenado_kg", "Milho recebido no armazém", "kg"),
    ("espera_min", "Espera da colhedora pela carreta", "min"),
    ("viagens", "Viagens concluídas", "viagens"),
)
INDICADORES_CLIMA_ATUAL = (
    ("temperatura_c", "Temperatura", "°C"),
    ("umidade_ar_pct", "Umidade relativa do ar", "%"),
    ("precipitacao_mm", "Precipitação", "mm"),
)
INDICADORES_PREVISAO = (
    ("min_c", "Temperatura mínima prevista", "°C"),
    ("max_c", "Temperatura máxima prevista", "°C"),
    ("chuva_pct", "Probabilidade máxima diária de chuva", "%"),
)


def exportar_csv(painel, clima):
    """Devolve CSV UTF-8 com BOM e valores ausentes em células vazias."""
    arquivo = StringIO(newline="")
    tabela = csv.writer(arquivo)
    tabela.writerow(("grupo", "entidade", "indicador", "valor", "unidade", "origem", "granularidade", "referencia"))

    for talhao in painel["talhoes"]:
        for campo, indicador, unidade, origem, granularidade in INDICADORES_TALHAO:
            tabela.writerow(("Talhões", talhao["id"], indicador, talhao[campo], unidade, origem, granularidade, ""))

    for item in painel["estoque"]:
        for campo, indicador in (("quantidade", "Estoque disponível"), ("minimo", "Estoque mínimo")):
            tabela.writerow(("Estoque", item["insumo"], indicador, item[campo], item["unidade"],
                             item.get("origem", "Inventário simulado") if campo == "quantidade" else "Inventário simulado",
                             "Insumo e posição atual", ""))

    tanques_exportados = set()
    for maquina in painel["maquinas"]:
        nome = maquina["nome"]
        if nome not in tanques_exportados:
            for campo, indicador in (("combustivel_l", "Combustível atual"), ("capacidade_l", "Capacidade do tanque")):
                tabela.writerow(("Máquinas", nome, indicador, maquina[campo], "L",
                                 maquina.get("origem_combustivel", "Telemetria simulada"),
                                 "Máquina e leitura atual", ""))
            tanques_exportados.add(nome)
        if maquina["insumo"]:
            tabela.writerow(("Máquinas", nome, "Insumo embarcado", maquina["quantidade"],
                             maquina["unidade"], maquina.get("origem_insumo", "Telemetria simulada"),
                             "Máquina, insumo e leitura atual", maquina["insumo"]))

    if "plantio" in painel:
        for campo, indicador, unidade in (
            ("area_ha", "Área plantada", "ha"),
            ("meta_ha", "Área planejada", "ha"),
            ("sementes_consumidas_kg", "Sementes consumidas", "kg"),
            ("diesel_consumido_l", "Diesel consumido no plantio", "L"),
        ):
            tabela.writerow(("Plantio", "Talhão A", indicador, painel["plantio"][campo], unidade,
                             "Simulação de plantio", "Talhão e acumulado da sessão", ""))

    for campo, indicador, unidade in INDICADORES_COLHEITA:
        tabela.writerow(("Colheita", "Talhão A", indicador, painel["colheita"][campo], unidade,
                         "Eventos simulados da colheita", "Talhão e ciclo simulado", ""))

    for campo, indicador, unidade in INDICADORES_CLIMA_ATUAL:
        if clima[campo] is not None:
            tabela.writerow(("Clima atual", clima["local"], indicador, clima[campo], unidade,
                             clima["fonte"], "Local e horário", clima["horario"]))
    for previsao in clima["previsao"]:
        for campo, indicador, unidade in INDICADORES_PREVISAO:
            tabela.writerow(("Previsão", clima["local"], indicador, previsao[campo], unidade,
                             clima["fonte"], "Local e dia", previsao["dia"]))

    return arquivo.getvalue().encode("utf-8-sig")
