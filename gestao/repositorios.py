"""Adaptadores de demonstração e MySQL para as mesmas entidades."""
import os
import secrets
from contextlib import contextmanager
from dataclasses import replace
from decimal import Decimal as D
from threading import Lock

from .ciclos import (
    CicloSafra, TalhaoCadastrado, area_valida, data_valida, nome_valido,
    validar_abertura, validar_encerramento,
)
from .dominio import Candidato, Insumo, Talhao, quantidade_de_movimento


def validar_movimento(tipo, quantidade):
    if tipo not in {"entrada", "saida"}:
        raise ValueError("Selecione entrada ou saída.")
    q = quantidade_de_movimento(quantidade)
    return q if tipo == "entrada" else -q


SEM_CICLO = "Sem cultivo ativo"


class RepositorioDemo:
    """Dados fictícios; estado em memória e sem acesso ao simulador."""

    def __init__(self):
        self.lock = Lock()
        self._itens = {
            "SEM-MILHO": Insumo("SEM-MILHO", "Sementes de milho", "kg", D("65"), D("25")),
            "DIESEL": Insumo("DIESEL", "Diesel", "L", D("350"), D("100")),
            "COBERTURA": Insumo("COBERTURA", "Sementes de cobertura", "kg", D("12"), D("20")),
        }

        self._talhoes = {
            "A": Talhao("A", D("4.00"), "Milho", True),
            "B": Talhao("B", D("3.20"), "Cobertura", False),
            "C": Talhao("C", D("2.50"), "Em recuperação", False),
        }
        self._nomes = {}
        self._candidatos = {
            "A": (Candidato("A", "Soja", None, True, True),
                  Candidato("A", "Milho", True, True, False)),
            "B": (Candidato("B", "Feijão", None, None, True),),
            "C": (Candidato("C", "Cobertura em faixa piloto", True, True, True),),
        }
        self._ciclos = {}
        self._proximo_id = 1

    def cadastrar_talhao(self, nome, area):
        nome, area = nome_valido(nome, "o nome do talhão"), area_valida(area)
        codigo = secrets.token_hex(12)
        with self.lock:
            self._talhoes[codigo] = Talhao(codigo, area, SEM_CICLO, False)
            self._nomes[codigo] = nome
        return codigo

    def historico_safras(self):
        with self.lock:
            return [
                (TalhaoCadastrado(t.codigo, self._nomes.get(t.codigo, f"Talhão {t.codigo}"),
                                  t.area_ha),
                 tuple(reversed(self._ciclos.get(t.codigo, ()))))
                for t in self._talhoes.values()
            ]

    def _talhao(self, codigo):
        talhao = self._talhoes.get(codigo)
        if talhao is None:
            raise ValueError("Talhão não encontrado.")
        return talhao

    def abrir_ciclo(self, codigo, cultura, plantio):
        cultura, plantio = nome_valido(cultura, "a cultura"), data_valida(plantio)
        with self.lock:
            talhao = self._talhao(codigo)
            ciclos = self._ciclos.setdefault(codigo, [])
            validar_abertura(ciclos[-1] if ciclos else None, plantio)
            ciclos.append(CicloSafra(self._proximo_id, cultura, plantio))
            self._proximo_id += 1
            self._talhoes[codigo] = replace(talhao, cultura_atual=cultura)

    def encerrar_ciclo(self, codigo, ciclo_id, encerramento):
        encerramento = data_valida(encerramento)
        with self.lock:
            talhao = self._talhao(codigo)
            ciclos = self._ciclos.get(codigo, [])
            validar_encerramento(ciclos[-1] if ciclos else None, ciclo_id, encerramento)
            ciclos[-1] = replace(ciclos[-1], encerramento=encerramento)
            self._talhoes[codigo] = replace(talhao, cultura_atual=SEM_CICLO)

    def estoque(self):
        with self.lock:
            return sorted(self._itens.values(), key=lambda i: i.nome)

    def safra(self):
        with self.lock:
            return [(t, self._candidatos.get(t.codigo, ())) for t in self._talhoes.values()]

    def movimentar(self, codigo, tipo, quantidade):
        delta = validar_movimento(tipo, quantidade)
        with self.lock:
            item = self._itens.get(codigo)
            if item is None:
                raise ValueError("Insumo não encontrado.")
            saldo = item.saldo + delta
            if saldo < 0:
                raise ValueError("Saldo insuficiente para essa saída.")
            if saldo >= D("1000000000"):
                raise ValueError("O saldo ultrapassaria o limite do app.")
            self._itens[codigo] = replace(item, saldo=saldo)


class RepositorioMySQL:
    """Cada movimentação trava o saldo de um item e grava o histórico na mesma transação."""

    def __init__(self, conectar):
        self._conectar = conectar

    @classmethod
    def do_ambiente(cls):
        import mysql.connector
        return cls(lambda: mysql.connector.connect(
            host=os.environ.get("FAZENDA_DB_HOST", "127.0.0.1"),
            port=int(os.environ.get("FAZENDA_DB_PORT", "3307")),
            database=os.environ.get("FAZENDA_DB_NAME", "fazenda_app"),
            user=os.environ.get("FAZENDA_DB_USER", "fazenda_app"),
            password=os.environ["FAZENDA_DB_PASSWORD"], connection_timeout=5,
        ))

    @contextmanager
    def _consulta(self):
        conexao = self._conectar()
        try:
            cursor = conexao.cursor()
            try:
                yield cursor
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise
            finally:
                cursor.close()
        finally:
            conexao.close()

    def amostras_solo_simuladas(self, talhao=None):
        """Lê amostras de demonstração; sem talhão, retorna todas."""
        filtro = " AND t.codigo = %s" if talhao is not None else ""
        parametros = ("simulada", talhao) if talhao is not None else ("simulada",)
        with self._consulta() as cursor:
            cursor.execute(
                "SELECT a.codigo_amostra, t.codigo, "
                "COALESCE(t.nome, CONCAT('Talhão ', t.codigo)), a.coletada_em, "
                "a.ph, a.longitude, a.latitude, a.origem "
                "FROM analise_solo a JOIN talhao t ON t.codigo = a.talhao_id "
                "WHERE a.origem = %s"
                + filtro + " ORDER BY t.codigo, a.codigo_amostra",
                parametros,
            )
            return cursor.fetchall()

    def cadastrar_talhao(self, nome, area):
        nome, area = nome_valido(nome, "o nome do talhão"), area_valida(area)
        codigo = secrets.token_hex(12)
        with self._consulta() as cursor:
            cursor.execute(
                "INSERT INTO talhao (codigo, nome, area_ha, cultura_atual) VALUES (%s,%s,%s,%s)",
                (codigo, nome, area, SEM_CICLO))
        return codigo

    def historico_safras(self):
        with self._consulta() as cursor:
            cursor.execute(
                "SELECT t.codigo, t.nome, t.area_ha, c.id, c.cultura, c.plantio, c.encerramento "
                "FROM talhao t LEFT JOIN ciclo_safra c ON c.talhao = t.codigo "
                "ORDER BY COALESCE(t.nome, t.codigo), t.codigo, c.id DESC")
            grupos = {}
            for codigo, nome, area, ciclo_id, cultura, plantio, encerramento in cursor:
                if codigo not in grupos:
                    grupos[codigo] = (TalhaoCadastrado(codigo, nome or f"Talhão {codigo}", area), [])
                if ciclo_id is not None:
                    grupos[codigo][1].append(CicloSafra(ciclo_id, cultura, plantio, encerramento))
        return [(t, tuple(ciclos)) for t, ciclos in grupos.values()]

    @staticmethod
    def _ultimo_ciclo_travado(cursor, codigo):
        # Serializa as duas operações de um mesmo talhão, mesmo se ainda não houver ciclos.
        cursor.execute("SELECT codigo FROM talhao WHERE codigo = %s FOR UPDATE", (codigo,))
        if cursor.fetchone() is None:
            raise ValueError("Talhão não encontrado.")
        cursor.execute(
            "SELECT id, cultura, plantio, encerramento FROM ciclo_safra "
            "WHERE talhao = %s ORDER BY id DESC LIMIT 1 FOR UPDATE", (codigo,))
        linha = cursor.fetchone()
        return CicloSafra(*linha) if linha else None

    def abrir_ciclo(self, codigo, cultura, plantio):
        cultura, plantio = nome_valido(cultura, "a cultura"), data_valida(plantio)
        with self._consulta() as cursor:
            ultimo = self._ultimo_ciclo_travado(cursor, codigo)
            validar_abertura(ultimo, plantio)
            cursor.execute("INSERT INTO ciclo_safra (talhao, cultura, plantio) VALUES (%s,%s,%s)",
                           (codigo, cultura, plantio))
            cursor.execute("UPDATE talhao SET cultura_atual = %s WHERE codigo = %s", (cultura, codigo))

    def encerrar_ciclo(self, codigo, ciclo_id, encerramento):
        encerramento = data_valida(encerramento)
        with self._consulta() as cursor:
            ultimo = self._ultimo_ciclo_travado(cursor, codigo)
            validar_encerramento(ultimo, ciclo_id, encerramento)
            cursor.execute("UPDATE ciclo_safra SET encerramento = %s WHERE id = %s",
                           (encerramento, ultimo.id))
            cursor.execute("UPDATE talhao SET cultura_atual = %s WHERE codigo = %s", (SEM_CICLO, codigo))

    def estoque(self):
        with self._consulta() as cursor:
            cursor.execute("SELECT codigo, nome, unidade, saldo, minimo FROM insumo ORDER BY nome")
            return [Insumo(*linha) for linha in cursor.fetchall()]

    def safra(self):
        with self._consulta() as cursor:
            cursor.execute("SELECT codigo, area_ha, cultura_atual, solo_revisado "
                           "FROM talhao ORDER BY codigo")
            talhoes = [Talhao(a, b, c, bool(d)) for a, b, c, d in cursor.fetchall()]
            cursor.execute("SELECT talhao, cultura, janela, agua, rotacao FROM candidato_safra "
                           "WHERE ciclo = 'proximo' ORDER BY talhao, cultura")
            grupos = {t.codigo: [] for t in talhoes}
            for codigo, cultura, *criterios in cursor.fetchall():
                criterios = [None if v is None else bool(v) for v in criterios]
                grupos[codigo].append(Candidato(codigo, cultura, *criterios))
            return [(t, grupos[t.codigo]) for t in talhoes]

    def movimentar(self, codigo, tipo, quantidade):
        delta = validar_movimento(tipo, quantidade)
        with self._consulta() as cursor:
            cursor.execute("SELECT saldo FROM insumo WHERE codigo = %s FOR UPDATE", (codigo,))
            linha = cursor.fetchone()
            if linha is None:
                raise ValueError("Insumo não encontrado.")
            novo = linha[0] + delta
            if novo < 0:
                raise ValueError("Saldo insuficiente para essa saída.")
            if novo >= D("1000000000"):
                raise ValueError("O saldo ultrapassaria o limite do app.")
            cursor.execute("UPDATE insumo SET saldo = %s WHERE codigo = %s", (novo, codigo))
            cursor.execute(
                "INSERT INTO movimento_estoque (insumo, tipo, quantidade, saldo_apos) "
                "VALUES (%s, %s, %s, %s)", (codigo, tipo, abs(delta), novo))
