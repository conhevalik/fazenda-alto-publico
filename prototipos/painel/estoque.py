"""Livro de movimentações e saldos do depósito da Fazenda Alto."""

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal


CATALOGO = (
    ("Sementes de milho", 65, "kg", 40),
    ("Sementes para cobertura", 18, "kg", 20),
    ("Fertilizante", 420, "kg", 180),
    ("Calcário", 780, "kg", 250),
    ("Diesel", 350, "L", 150),
)

_INSUMOS = {item[0] for item in CATALOGO}
_MAXIMO_MILESIMOS = 999_999_999_999


def _agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _texto(valor, rotulo, *, obrigatorio=True, limite=160):
    if not isinstance(valor, str):
        raise ValueError(f"{rotulo} inválido.")
    valor = valor.strip()
    if (obrigatorio and not valor) or len(valor) > limite:
        raise ValueError(f"Informe {rotulo.lower()} com até {limite} caracteres.")
    return valor


def _quantidade_milesimos(valor):
    if not isinstance(valor, str) or not re.fullmatch(
        r"[0-9]{1,9}(?:[.,][0-9]{1,3})?", valor.strip()
    ):
        raise ValueError("Informe uma quantidade com até nove inteiros e três casas decimais.")
    return int(Decimal(valor.strip().replace(",", ".")) * 1000)


class Estoque:
    """Registra movimentações em transações SQLite, com precisão de milésimos."""

    def __init__(self, caminho):
        self.caminho = caminho
        with self.transacao() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS movimentacoes (
                    id INTEGER PRIMARY KEY,
                    data TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    insumo TEXT NOT NULL,
                    delta INTEGER NOT NULL,
                    quantidade_informada INTEGER NOT NULL,
                    operador TEXT NOT NULL,
                    referencia TEXT NOT NULL,
                    lote TEXT NOT NULL,
                    chave TEXT UNIQUE
                )
            """)
            con.execute("""
                CREATE TABLE IF NOT EXISTS plantio_estado (
                    id INTEGER PRIMARY KEY,
                    dados TEXT NOT NULL
                )
            """)
            for insumo, inicial, _, _ in CATALOGO:
                quantidade = inicial * 1000
                con.execute("""
                    INSERT INTO movimentacoes
                        (data, tipo, insumo, delta, quantidade_informada, operador,
                         referencia, lote, chave)
                    VALUES (?, 'inicial', ?, ?, ?, 'Sistema', 'Inventário inicial simulado', '', ?)
                    ON CONFLICT(chave) DO NOTHING
                """, (_agora(), insumo, quantidade, quantidade, f"inicial:{insumo}"))

    @contextmanager
    def transacao(self, *, escrita=True):
        """Compartilha uma transação entre o livro do depósito e o estado do plantio."""
        con = sqlite3.connect(self.caminho, timeout=5)
        try:
            con.execute("BEGIN IMMEDIATE" if escrita else "BEGIN")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    def saldos(self, con):
        """Calcula o saldo em milésimos por insumo a partir do livro."""
        return dict(con.execute(
            "SELECT insumo, SUM(delta) FROM movimentacoes GROUP BY insumo"
        ))

    def _registrar(self, con, tipo, insumo, quantidade, operador, referencia, lote, chave):
        dados = (tipo, insumo, quantidade, operador, referencia, lote)
        if chave is not None:
            anterior = con.execute("""
                SELECT tipo, insumo, quantidade_informada, operador, referencia, lote
                FROM movimentacoes WHERE chave = ?
            """, (chave,)).fetchone()
            if anterior is not None:
                if anterior == dados:
                    return False
                raise ValueError("Este formulário já foi usado. Atualize a página.")

        saldo = self.saldos(con)[insumo]
        delta = quantidade
        if tipo in ("saida", "abastecimento"):
            delta = -quantidade
        elif tipo == "ajuste":
            delta = quantidade - saldo
        if saldo + delta < 0:
            raise ValueError("Saldo insuficiente para a saída.")
        if saldo + delta > _MAXIMO_MILESIMOS:
            raise ValueError("O saldo resultante ultrapassa o limite do sistema.")

        con.execute("""
            INSERT INTO movimentacoes
                (data, tipo, insumo, delta, quantidade_informada, operador, referencia, lote, chave)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (_agora(), tipo, insumo, delta, quantidade, operador, referencia, lote, chave))
        return True

    def registrar(self, tipo, insumo, quantidade, operador, referencia, lote, chave):
        """Lança entrada, saída ou contagem física. Retorna False para um reenvio idêntico."""
        if tipo not in ("entrada", "saida", "ajuste"):
            raise ValueError("Tipo de movimentação inválido.")
        if not isinstance(insumo, str) or insumo not in _INSUMOS:
            raise ValueError("Insumo inválido.")
        quantidade = _quantidade_milesimos(quantidade)
        if quantidade == 0 and tipo != "ajuste":
            raise ValueError("A quantidade deve ser maior que zero.")
        operador = _texto(operador, "Operador")
        referencia = _texto(referencia, "Referência")
        lote = _texto(lote, "Lote", obrigatorio=False)
        chave = _texto(chave, "Chave", limite=80)
        with self.transacao() as con:
            return self._registrar(
                con, tipo, insumo, quantidade, operador, referencia, lote, f"manual:{chave}"
            )

    def baixar_plantio(self, con, insumo, milesimos, referencia):
        """Debita um abastecimento usando a mesma transação da semeadora."""
        if insumo not in _INSUMOS or type(milesimos) is not int or milesimos <= 0:
            raise ValueError("Baixa de abastecimento inválida.")
        referencia = _texto(referencia, "Referência")
        self._registrar(con, "abastecimento", insumo, milesimos, "Simulador", referencia, "", None)

    def itens(self, con):
        """Devolve a posição atual por insumo, na conexão do chamador."""
        saldos = self.saldos(con)
        return [
            {"insumo": nome, "quantidade": saldos[nome] / 1000,
             "unidade": unidade, "minimo": minimo}
            for nome, _, unidade, minimo in CATALOGO
        ]

    def retrato(self, con=None):
        """Devolve os saldos e o histórico em uma leitura consistente."""
        if con is None:
            with self.transacao(escrita=False) as conexao:
                return self.retrato(conexao)

        historico = con.execute("""
            SELECT data, tipo, insumo, delta, operador, referencia, lote
            FROM movimentacoes ORDER BY id DESC
        """).fetchall()
        unidades = {nome: unidade for nome, _, unidade, _ in CATALOGO}
        return {
            "itens": self.itens(con),
            "historico": [
                {"data": data, "tipo": tipo, "insumo": insumo, "quantidade": delta / 1000,
                 "unidade": unidades[insumo], "operador": operador,
                 "referencia": referencia, "lote": lote}
                for data, tipo, insumo, delta, operador, referencia, lote in historico
            ],
        }
