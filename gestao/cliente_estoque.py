"""Cliente HTTP da central para consultar o estoque em JSON."""
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.request import urlopen


@dataclass(frozen=True)
class InsumoDaAPI:
    codigo: str
    nome: str
    unidade: str
    saldo: Decimal
    minimo: Decimal
    baixo: bool


class EstoqueIndisponivel(Exception):
    """A API não respondeu ou não devolveu o formato esperado."""


class ClienteEstoque:
    def __init__(self, porta: int = 8002):
        if not 1 <= porta <= 65535:
            raise ValueError("Porta da API de estoque inválida.")
        self._url = f"http://127.0.0.1:{porta}/estoque"

    def estoque(self) -> list[InsumoDaAPI]:
        try:
            with urlopen(self._url, timeout=6) as resposta:
                dados = json.load(resposta)
            if not isinstance(dados, list):
                raise ValueError("A resposta deve ser uma lista.")
            return [self._insumo(item) for item in dados]
        except (OSError, ValueError, KeyError, TypeError, InvalidOperation) as erro:
            raise EstoqueIndisponivel("Não foi possível consultar a API de estoque.") from erro

    @staticmethod
    def _insumo(item: dict) -> InsumoDaAPI:
        if not isinstance(item, dict) or any(not isinstance(item[c], str)
                                             for c in ("codigo", "nome", "unidade", "saldo", "minimo")):
            raise ValueError("Insumo com campos inválidos.")
        saldo, minimo = Decimal(item["saldo"]), Decimal(item["minimo"])
        if not saldo.is_finite() or not minimo.is_finite() or not isinstance(item["repor"], bool):
            raise ValueError("Saldo, mínimo ou alerta inválido.")
        # O painel mostra a decisão da API; ele não recalcula a regra de reposição.
        return InsumoDaAPI(item["codigo"], item["nome"], item["unidade"],
                           saldo, minimo, item["repor"])
