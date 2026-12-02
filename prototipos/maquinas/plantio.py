"""Plantio de milho no talhão A com controle de sementes e diesel."""

import json
from decimal import Decimal
from threading import Lock

from prototipos.maquinas.modelo import AREA_HA, SEMEADORA


# Hipótese do cenário didático. A dose real depende do lote e da população alvo.
SEMENTES_KG_HA = 15
CAPACIDADE_SEMENTES_KG = 60
CAPACIDADE_DIESEL_L = 140
# Usa mililitros nas movimentações para conservar exatamente o volume.
DIESEL_ML_HA = round(1000 * SEMEADORA.consumo_l_h / SEMEADORA.capacidade_ha_h)


class Plantio:
    """Controla um ciclo de plantio. O modelo registra apenas sementes e diesel."""

    def __init__(self):
        self._lock = Lock()
        self._area_ha = 0
        self._sementes_kg = 22
        self._diesel_ml = 96_000
        self._sementes_deposito_kg = 65
        self._diesel_deposito_ml = 350_000
        self._historico = []
        self._versao = 0

    def _tem_insumos(self):
        return self._sementes_kg >= SEMENTES_KG_HA and self._diesel_ml >= DIESEL_ML_HA

    def _estado(self):
        if self._area_ha == AREA_HA:
            return "Plantio concluído"
        if not self._tem_insumos():
            return "Reabastecimento necessário"
        if self._area_ha:
            return "Plantio em andamento"
        return "Pronto para plantar"

    def retrato(self):
        """Devolve os saldos e o progresso em uma única leitura consistente."""
        with self._lock:
            return {
                "area_ha": self._area_ha,
                "meta_ha": AREA_HA,
                "sementes_kg": self._sementes_kg,
                "diesel_l": self._diesel_ml / 1000,
                "sementes_deposito_kg": self._sementes_deposito_kg,
                "diesel_deposito_l": self._diesel_deposito_ml / 1000,
                "sementes_consumidas_kg": self._area_ha * SEMENTES_KG_HA,
                "diesel_consumido_l": self._area_ha * DIESEL_ML_HA / 1000,
                "historico": self._historico.copy(),
                "estado": self._estado(),
                "versao": self._versao,
            }

    def comandar(self, acao, versao):
        """Executa uma transferência ou planta 1 ha na versão exibida ao usuário."""
        with self._lock:
            if type(versao) is not int or versao != self._versao:
                raise ValueError("O plantio mudou. Atualize o painel antes de enviar outro comando.")
            if acao not in ("abastecer", "plantar"):
                raise ValueError("Comando de plantio inválido.")
            if self._area_ha == AREA_HA:
                raise ValueError("O plantio do talhão A já foi concluído.")
            if acao == "abastecer":
                evento = self._abastecer()
            else:
                evento = self._plantar()
            self._historico.append(evento)
            self._versao += 1

    def _abastecer(self):
        sementes = min(CAPACIDADE_SEMENTES_KG - self._sementes_kg, self._sementes_deposito_kg)
        diesel = min(CAPACIDADE_DIESEL_L * 1000 - self._diesel_ml, self._diesel_deposito_ml)
        if sementes == 0 and diesel == 0:
            raise ValueError("Não há sementes ou diesel que possam ser transferidos no momento.")
        self._sementes_deposito_kg -= sementes
        self._sementes_kg += sementes
        self._diesel_deposito_ml -= diesel
        self._diesel_ml += diesel
        litros = f"{diesel / 1000:.3f}".replace(".", ",")
        quilos = str(sementes).replace(".", ",")
        return f"Abastecimento: {quilos} kg de sementes e {litros} L de diesel."

    def _plantar(self):
        if not self._tem_insumos():
            raise ValueError("Abasteça a máquina com sementes e diesel para plantar mais 1 ha.")
        self._area_ha += 1
        self._sementes_kg -= SEMENTES_KG_HA
        self._diesel_ml -= DIESEL_ML_HA
        return f"Plantio: 1 ha concluído. Total no talhão A de {self._area_ha} ha."


class PlantioPersistente:
    """Grava a transferência e a posição da máquina na mesma transação."""

    CAMPOS = ("_area_ha", "_sementes_kg", "_diesel_ml", "_historico", "_versao")

    def __init__(self, estoque):
        self.estoque = estoque

    def _carregar(self, conexao):
        modelo = Plantio()
        linha = conexao.execute("SELECT dados FROM plantio_estado WHERE id = 1").fetchone()
        if linha:
            dados = json.loads(linha[0])
            dados["_sementes_kg"] = Decimal(dados["_sementes_kg"])
            for campo, valor in dados.items():
                setattr(modelo, campo, valor)
        saldos = self.estoque.saldos(conexao)
        modelo._sementes_deposito_kg = Decimal(saldos["Sementes de milho"]) / 1000
        modelo._diesel_deposito_ml = saldos["Diesel"]
        return modelo

    def retrato(self):
        with self.estoque.transacao(escrita=False) as conexao:
            modelo = self._carregar(conexao)
            retrato = modelo.retrato()
            for campo in ("sementes_kg", "sementes_deposito_kg"):
                retrato[campo] = float(retrato[campo])
            retrato["estoque"] = self.estoque.itens(conexao)
            return retrato

    def comandar(self, acao, versao):
        with self.estoque.transacao() as conexao:
            modelo = self._carregar(conexao)
            sementes_antes = modelo._sementes_deposito_kg
            diesel_antes = modelo._diesel_deposito_ml
            modelo.comandar(acao, versao)
            for insumo, quantidade in (
                ("Sementes de milho", int((sementes_antes - modelo._sementes_deposito_kg) * 1000)),
                ("Diesel", diesel_antes - modelo._diesel_deposito_ml),
            ):
                if quantidade:
                    self.estoque.baixar_plantio(conexao, insumo, quantidade, f"Talhão A · abastecimento {modelo._versao}")
            dados = {campo: getattr(modelo, campo) for campo in self.CAMPOS}
            dados["_sementes_kg"] = str(dados["_sementes_kg"])
            conexao.execute("INSERT OR REPLACE INTO plantio_estado (id, dados) VALUES (1, ?)", (json.dumps(dados),))
