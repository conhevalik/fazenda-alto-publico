"""Ciclo mecanizado fictício do milho, com eventos e transferências de carga."""

from dataclasses import dataclass
from random import Random


AREA_HA = 4
CAPACIDADE_COLHEDORA_KG = 4000
CAPACIDADE_CARRETA_KG = 8000
DESCARGA_H = 5 / 60
VIAGEM_H = 45 / 60


@dataclass(frozen=True)
class Conjunto:
    nome: str
    largura_m: float
    velocidade_kmh: float
    eficiencia: float
    consumo_l_h: float

    @property
    def capacidade_ha_h(self):
        return self.largura_m * self.velocidade_kmh * self.eficiencia / 10


TRITURADOR = Conjunto("Trator + triturador de palha", 2.8, 6, 0.75, 11)
SEMEADORA = Conjunto("Trator + semeadora-adubadora", 3.6, 5.5, 0.75, 13)
DISTRIBUIDOR = Conjunto("Trator + distribuidor", 12, 7, 0.7, 10)
PULVERIZADOR = Conjunto("Pulverizador", 16, 8, 0.7, 9)
COLHEDORA = Conjunto("Colhedora + plataforma de milho", 4.5, 4.5, 0.75, 23)
CARRETA = "Trator + carreta graneleira"
ARMAZEM = "Armazém"


class Despachante:
    """Registra o protocolo local. enviar e registrar são os pontos de adaptação ao transporte."""

    def __init__(self):
        self.eventos = []
        self.combustivel_l = 0.0
        self._proxima_ordem = 1

    def registrar(self, dia, maquina, evento, **detalhes):
        self.eventos.append({
            "dia": dia, "maquina": maquina, "evento": evento, "detalhes": detalhes,
        })

    def enviar(self, dia, maquina, tarefa, **detalhes):
        ordem = self._proxima_ordem
        self._proxima_ordem += 1
        self.registrar(dia, maquina, "ordem", ordem=ordem, tarefa=tarefa, **detalhes)
        self.registrar(dia, maquina, "aceite", ordem=ordem)
        return ordem

    def concluir(self, dia, maquina, ordem, horas, litros_hora, **detalhes):
        litros = horas * litros_hora
        self.combustivel_l += litros
        self.registrar(
            dia, maquina, "conclusao", ordem=ordem, horas=round(horas, 2),
            combustivel_l=round(litros, 2), **detalhes,
        )

    def campo(self, dia, conjunto, tarefa):
        ordem = self.enviar(dia, conjunto.nome, tarefa, talhao="A", area_ha=AREA_HA)
        capacidade = conjunto.capacidade_ha_h
        self.registrar(
            dia, conjunto.nome, "telemetria", ordem=ordem, area_ha=AREA_HA,
            largura_m=conjunto.largura_m, velocidade_kmh=conjunto.velocidade_kmh,
            eficiencia=conjunto.eficiencia, capacidade_ha_h=round(capacidade, 2),
        )
        self.concluir(dia, conjunto.nome, ordem, AREA_HA / capacidade, conjunto.consumo_l_h)


def colher(despacho, dia, produtividade):
    """Simula horas relativas ao início da colheita e uma única carreta em trânsito."""
    ordem = despacho.enviar(dia, COLHEDORA.nome, "Colher milho", talhao="A", area_ha=AREA_HA)
    pendente = AREA_HA * produtividade
    colhido = armazenado = carga = viagens = 0
    horas = chegada_carreta = 0.0
    entrega_pendente = None

    def receber_entrega():
        nonlocal armazenado, entrega_pendente
        kg, id_viagem = entrega_pendente
        armazenado += kg
        despacho.registrar(dia, ARMAZEM, "entrega", ordem=id_viagem, kg=kg,
                           acumulado_kg=armazenado, hora_h=round(chegada_carreta, 2))
        despacho.concluir(dia, CARRETA, id_viagem, VIAGEM_H, 8, kg=kg)
        entrega_pendente = None

    while pendente:
        lote = min(CAPACIDADE_COLHEDORA_KG, pendente)
        pendente -= lote
        colhido += lote
        fim_lote = horas + lote / produtividade / COLHEDORA.capacidade_ha_h
        if entrega_pendente and chegada_carreta <= fim_lote:
            receber_entrega()
        horas = fim_lote
        despacho.registrar(
            dia, COLHEDORA.nome, "telemetria", ordem=ordem, tanque_kg=lote,
            area_ha=round(colhido / produtividade, 2),
            capacidade_ha_h=round(COLHEDORA.capacidade_ha_h, 2), hora_h=round(horas, 2),
        )
        if entrega_pendente:
            despacho.registrar(
                dia, COLHEDORA.nome, "espera", ordem=ordem, motivo="Carreta em viagem",
                duracao_min=round((chegada_carreta - horas) * 60, 1),
            )
            horas = chegada_carreta
            receber_entrega()

        horas += DESCARGA_H
        carga += lote
        despacho.registrar(
            dia, COLHEDORA.nome, "descarga", ordem=ordem, destino=CARRETA, kg=lote,
            carga_carreta_kg=carga, hora_h=round(horas, 2),
        )
        if carga == CAPACIDADE_CARRETA_KG or not pendente:
            viagens += 1
            id_viagem = despacho.enviar(dia, CARRETA, "Transportar grãos", destino=ARMAZEM, kg=carga)
            despacho.registrar(
                dia, CARRETA, "telemetria", ordem=id_viagem, carga_kg=carga, hora_h=round(horas, 2),
            )
            entrega_pendente = (carga, id_viagem)
            chegada_carreta = horas + VIAGEM_H
            carga = 0

    despacho.concluir(dia, COLHEDORA.nome, ordem, horas, COLHEDORA.consumo_l_h, kg=colhido)
    receber_entrega()  # O último lote pode chegar depois de a colhedora terminar.
    return colhido, armazenado, viagens


def simular(seed=42, *, autorizar_pulverizacao=False):
    """Executa uma safra reproduzível, sem acionar equipamentos físicos."""
    sorteio = Random(seed)
    despacho = Despachante()
    palhada_irregular = sorteio.random() < 0.7
    despacho.registrar(
        0, "Gestão da fazenda", "decisao", tarefa="Manejo pré-plantio",
        motivo="Palhada irregular" if palhada_irregular else "Cobertura uniforme",
        executar=palhada_irregular,
    )
    if palhada_irregular:
        despacho.campo(0, TRITURADOR, "Distribuir e reduzir resíduos superficiais")

    dia_plantio = sorteio.randint(1, 3)
    for dia in range(dia_plantio):
        despacho.registrar(
            dia, SEMEADORA.nome, "bloqueio", tarefa="Semear", motivo="Chuva e solo sem condição de tráfego",
        )
    despacho.campo(dia_plantio, SEMEADORA, "Semear e adubar na linha")
    despacho.campo(dia_plantio + 25, DISTRIBUIDOR, "Adubação de cobertura")
    despacho.registrar(
        dia_plantio + 32, PULVERIZADOR.nome, "decisao",
        tarefa="Avaliar pulverização", executar=autorizar_pulverizacao,
        motivo="Teste autorizado no cenário" if autorizar_pulverizacao else "Sem autorização no cenário",
    )
    if autorizar_pulverizacao:
        despacho.campo(dia_plantio + 32, PULVERIZADOR, "Simular passagem de pulverização")
    dia_maturidade = dia_plantio + 100
    despacho.registrar(
        dia_maturidade, "Talhão A", "telemetria", estadio="Maturidade fisiológica",
        motivo="Aguardar secagem dos grãos antes de colher",
    )
    dia_colheita = dia_maturidade + 12
    produtividade = sorteio.randint(6500, 8200)
    colhido, armazenado, viagens = colher(despacho, dia_colheita, produtividade)
    return {
        "resumo": {
            "semente": seed,
            "talhao": "A",
            "area_ha": AREA_HA,
            "dias_simulados": dia_colheita + 1,
            "milho_colhido_kg": colhido,
            "milho_armazenado_kg": armazenado,
            "combustivel_l": round(despacho.combustivel_l, 2),
            "viagens": viagens,
        },
        "eventos": despacho.eventos,
    }
