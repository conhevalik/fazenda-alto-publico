"""Dados do painel, incluindo laudos didáticos e estoques fictícios.

A umidade de A e B vem do controlador da maquete e os saldos do
plantio vêm da simulação quando ela está disponível.
"""

from prototipos.painel.estoque import CATALOGO


_TALHOES = (
    {
        "id": "A",
        "cultura": "Milho de primeira safra no cenário simulado",
        "vess": 1.87,
        "ph": 5.6,
        "fosforo_mg_dm3": 32,
        "potassio_mmolc_dm3": 2.8,
        "saturacao_bases_pct": 63.5,
        "rotacao": "Avaliar uma leguminosa de cobertura após o milho, conforme a janela e a disponibilidade de água.",
        "acao": "Conservar a cobertura e repetir a avaliação estrutural após a safra.",
    },
    {
        "id": "B",
        "cultura": "Cobertura do solo nesta safra",
        "vess": 2.87,
        "ph": 5.0,
        "fosforo_mg_dm3": 15,
        "potassio_mmolc_dm3": 1.6,
        "saturacao_bases_pct": 44.9,
        "rotacao": "Comparar opções de plantas de cobertura após delimitar a faixa compactada.",
        "acao": "Reavaliar o ponto 4, o entorno e as referências na camada de 10 a 30 cm.",
    },
    {
        "id": "C",
        "cultura": "Em recuperação, com faixa piloto de braquiária planejada",
        "vess": 3.73,
        "ph": 4.5,
        "fosforo_mg_dm3": 6,
        "potassio_mmolc_dm3": 0.8,
        "saturacao_bases_pct": 25.5,
        "rotacao": "Testar cobertura em faixa piloto quando houver umidade e avaliar o estabelecimento.",
        "acao": "Preservar palhada e acompanhar compactação e acidez no subsolo antes de avaliar cultivo comercial.",
    },
)

_MAQUINAS = (
    ("Trator e triturador de palha", "Disponível", 89, 140, "Sem insumo a bordo", None, None),
    ("Trator e semeadora-adubadora", "Em preparação", 96, 140, "Sementes", 22, "kg"),
    ("Trator e semeadora-adubadora", "Em preparação", 96, 140, "Fertilizante", 120, "kg"),
    ("Trator e distribuidor", "Disponível", 74, 140, "Fertilizante", 160, "kg"),
    ("Pulverizador", "Em espera", 75, 120, "Tanque de calda", 0, "L"),
    ("Colhedora", "Em espera", 190, 320, "Grãos no tanque", 0, "kg"),
    ("Trator e carreta graneleira", "Disponível", 78, 140, "Grãos na carreta", 0, "kg"),
)


def montar_painel(irrigacao, colheita, plantio=None):
    """Monta um retrato com a leitura atual e o resumo de uma safra simulada."""
    umidades = (irrigacao["umidade_a"], irrigacao["umidade_b"], None)
    painel = {
        "talhoes": [
            {**talhao, "umidade_pct": umidade}
            for talhao, umidade in zip(_TALHOES, umidades)
        ],
        "estoque": [
            {"insumo": insumo, "quantidade": quantidade, "unidade": unidade, "minimo": minimo}
            for insumo, quantidade, unidade, minimo in CATALOGO
        ],
        "maquinas": [
            {
                "nome": nome, "estado": estado, "combustivel_l": combustivel,
                "capacidade_l": capacidade, "insumo": insumo,
                "quantidade": quantidade, "unidade": unidade,
            }
            for nome, estado, combustivel, capacidade, insumo, quantidade, unidade in _MAQUINAS
        ],
        "colheita": dict(colheita["etapas"][-1]),
    }

    if plantio is not None:
        painel["plantio"] = plantio
        if "estoque" in plantio:
            painel["estoque"] = [
                {**item, "origem": "Movimentações do depósito"} for item in plantio["estoque"]
            ]
        else:
            for item in painel["estoque"]:
                campo = {"Sementes de milho": "sementes_deposito_kg", "Diesel": "diesel_deposito_l"}.get(item["insumo"])
                if campo:
                    item["quantidade"] = plantio[campo]
                    item["origem"] = "Simulação de plantio"
        for maquina in painel["maquinas"]:
            if maquina["nome"] == "Trator e semeadora-adubadora":
                maquina["estado"] = plantio["estado"]
                maquina["combustivel_l"] = plantio["diesel_l"]
                maquina["origem_combustivel"] = "Simulação de plantio"
                if maquina["insumo"] == "Sementes":
                    maquina["quantidade"] = plantio["sementes_kg"]
                    maquina["origem_insumo"] = "Simulação de plantio"
    return painel
