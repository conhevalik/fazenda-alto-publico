"""Adaptador do simulador local para testes. Não copia dados para o MySQL."""
import csv
import io
import json
import os
from decimal import Decimal
from urllib.request import urlopen

from .dominio import Insumo
from .repositorios import RepositorioDemo


class RepositorioMaquete(RepositorioDemo):
    """Lê os contratos já usados pela maquete para não duplicar regras."""
    def __init__(self, ler=None):
        super().__init__()
        self._ler = ler or self._ler_local

    @staticmethod
    def _ler_local(rota):
        porta = int(os.environ.get("FAZENDA_MAQUETE_PORT", "8000"))
        with urlopen(f"http://127.0.0.1:{porta}" + rota, timeout=4) as resposta:
            return resposta.read()

    def estoque(self):
        texto = self._ler("/painel/power-bi.csv").decode("utf-8-sig")
        itens = {}
        for linha in csv.DictReader(io.StringIO(texto)):
            if linha["grupo"] == "Estoque":
                itens.setdefault((linha["entidade"], linha["unidade"]), {})[
                    linha["indicador"]] = Decimal(linha["valor"])
        return [
            Insumo(nome, nome, unidade, dados["Estoque disponível"], dados["Estoque mínimo"])
            for (nome, unidade), dados in sorted(itens.items())
        ]

    def colheita(self):
        dados = json.loads(self._ler("/api/colheita"))
        return dados["talhao"], dados["etapas"][-1]

    def movimentar(self, *_args):
        raise ValueError("No modo maquete, registre os movimentos no simulador.")
