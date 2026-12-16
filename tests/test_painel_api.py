"""Testa a central com respostas reais via HTTP de uma API de teste."""
import json
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

from gestao.__main__ import criar_app
from gestao.repositorios import RepositorioDemo


class MaqueteSemLeituraDireta(RepositorioDemo):
    def estoque(self):
        raise AssertionError("A central não deve ler o estoque direto no modo maquete.")

    def colheita(self):
        return "A", {"armazenado_kg": 32072, "viagens": 4, "espera_min": 0}


@contextmanager
def servidor(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as app:
        thread = Thread(target=app.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
        thread.start()
        try:
            yield app.server_port
        finally:
            app.shutdown()
            thread.join()


def api_de_teste(estado):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/estoque":
                return self.send_error(404)
            self.send_response(estado.get("status", 200))
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(estado["dados"]).encode())

        def log_message(self, *_args):
            pass

    return Handler


class PainelViaAPITest(unittest.TestCase):
    def test_atualiza_saldo_alerta_e_csv_por_http(self):
        item = {"codigo": "DIESEL", "nome": "Diesel", "unidade": "L",
                "saldo": "350", "minimo": "150", "repor": False}
        with servidor(api_de_teste({"dados": [item]})) as api_porta:
            with servidor(criar_app(MaqueteSemLeituraDireta(), "maquete",
                                   porta_api_estoque=api_porta)) as painel_porta:
                url = f"http://127.0.0.1:{painel_porta}"
                with urlopen(url, timeout=2) as resposta:
                    antes = resposta.read().decode()
                self.assertIn("Fonte do estoque: API REST", antes)
                self.assertIn("350 L</td><td>150 L</td><td>Regular", antes)

                self.assertIn('href="/estoque/atualizar">Atualizar estoque', antes)
                self.assertIn('href="/estoque/atualizar">Estoque</a>', antes)
                self.assertIn("Última consulta:", antes)
                item.update(saldo="140", repor=True)
                atualizar = url + "/estoque/atualizar"
                with urlopen(atualizar, timeout=2) as resposta:
                    self.assertTrue(resposta.geturl().endswith("/#estoque"))
                    depois = resposta.read().decode()
                self.assertIn('140 L</td><td>150 L</td><td class="alerta">Repor', depois)
                with urlopen(atualizar, timeout=2) as resposta:
                    self.assertIn("140 L</td>", resposta.read().decode())
                with urlopen(url + "/bi/estoque.csv", timeout=2) as resposta:
                    self.assertIn("DIESEL,Diesel,L,140,150,1", resposta.read().decode("utf-8-sig"))

    def test_resposta_invalida_ou_503_nao_simula_saldo_zero(self):
        for estado in ({"status": 503, "dados": []}, {"dados": {"erro": "inválido"}},
                       {"dados": [{"codigo": "DIESEL", "saldo": "NaN"}]}):
            with self.subTest(estado=estado), servidor(api_de_teste(estado)) as api_porta:
                with servidor(criar_app(MaqueteSemLeituraDireta(), "maquete",
                                       porta_api_estoque=api_porta)) as painel_porta:
                    url = f"http://127.0.0.1:{painel_porta}"
                    with urlopen(url, timeout=2) as resposta:
                        html = resposta.read().decode()
                    self.assertIn("API de estoque indisponível", html)
                    self.assertNotIn("Última consulta:", html)
                    self.assertIn("Colheita de teste", html)
                    self.assertIn("Insumos</small><strong>—", html)
                    with self.assertRaises(HTTPError) as erro:
                        urlopen(url + "/bi/estoque.csv", timeout=2)
                    self.assertEqual(erro.exception.code, 503)
                    erro.exception.close()
