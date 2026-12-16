"""Exercita o filtro de solo pelo mesmo formulário HTTP usado na central."""
import unittest
from decimal import Decimal
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import urlopen

from gestao.__main__ import criar_app
from gestao.repositorios import RepositorioDemo, RepositorioMySQL
from test_painel_api import servidor


class SoloDeTeste(RepositorioDemo):
    def __init__(self):
        super().__init__()
        self.consultas = []
        self.valores = {"A": "4.90", "B": "5.60", "C": "6.20"}

    def amostras_solo_simuladas(self, talhao=None):
        self.consultas.append(talhao)
        return [(codigo, codigo, "", None, Decimal(ph))
                for codigo, ph in self.valores.items()
                if talhao is None or talhao == codigo]


class FiltroSoloTest(unittest.TestCase):
    def ler(self, porta, caminho):
        with urlopen(f"http://127.0.0.1:{porta}{caminho}", timeout=2) as resposta:
            return resposta.read().decode().split('<section id="solo"', 1)[1].split("</section>")[0]

    def test_todos_e_talhoes_individuais(self):
        repo = SoloDeTeste()
        with servidor(criar_app(repo, "mysql")) as porta:
            for caminho in ("/", "/?talhao_solo="):
                html = self.ler(porta, caminho)
                for ph in ("4,90", "5,60", "6,20"):
                    self.assertIn(ph, html)
            for codigo, ph in (("A", "4,90"), ("B", "5,60"), ("C", "6,20")):
                with self.subTest(codigo=codigo):
                    html = self.ler(porta, f"/?talhao_solo={codigo}")
                    self.assertIn(f'value="{codigo}" selected', html)
                    self.assertIn(f"<td>{codigo}</td><td>{ph}</td>", html)
                    self.assertEqual(html.count("<tbody><tr>"), 1)
                    self.assertEqual(html.count("<tr>"), 2)
        self.assertEqual(repo.consultas, [None, None, "A", "B", "C"])

    def test_selecao_vazia_ainda_permite_trocar_filtro(self):
        repo = SoloDeTeste()
        del repo.valores["B"]
        with servidor(criar_app(repo, "mysql")) as porta:
            html = self.ler(porta, "/?talhao_solo=B")
        self.assertIn("Nenhuma amostra simulada", html)
        self.assertIn('value="B" selected', html)
        self.assertIn('name="talhao_solo"', html)

    def test_rejeita_valor_desconhecido_ou_repetido_sem_consultar(self):
        repo = SoloDeTeste()
        with servidor(criar_app(repo, "mysql")) as porta:
            for caminho in ("/?talhao_solo=D", "/?talhao_solo=A&talhao_solo=B"):
                with self.assertRaises(HTTPError) as recebido:
                    self.ler(porta, caminho)
                self.assertEqual(recebido.exception.code, 400)
                recebido.exception.close()
        self.assertEqual(repo.consultas, [])

    def test_sql_mantem_origem_simulada_e_parametriza_talhao(self):
        conexao = Mock()
        cursor = conexao.cursor.return_value
        repo = RepositorioMySQL(lambda: conexao)
        repo.amostras_solo_simuladas("B")
        consulta, valores = cursor.execute.call_args.args
        self.assertIn("WHERE a.origem = %s AND t.codigo = %s", consulta)
        self.assertEqual(valores, ("simulada", "B"))
        repo.amostras_solo_simuladas()
        consulta, valores = cursor.execute.call_args.args
        self.assertNotIn("AND t.codigo", consulta)
        self.assertEqual(valores, ("simulada",))
