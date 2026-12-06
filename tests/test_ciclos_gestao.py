import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from gestao.__main__ import criar_app
from gestao.repositorios import RepositorioDemo


class CiclosTest(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioDemo()

    def ciclos(self, codigo):
        return dict((talhao.codigo, ciclos) for talhao, ciclos in self.repo.historico_safras())[codigo]

    def test_cadastro_e_rotacao_preservam_historico(self):
        codigo = self.repo.cadastrar_talhao("  Gleba Norte  ", "4,25")
        talhao, ciclos = next(x for x in self.repo.historico_safras() if x[0].codigo == codigo)
        self.assertEqual((talhao.nome, talhao.area_ha, ciclos), ("Gleba Norte", Decimal("4.25"), ()))
        self.repo.abrir_ciclo(codigo, "Milho", "2026-10-10")
        id_milho = self.ciclos(codigo)[0].id
        self.repo.encerrar_ciclo(codigo, str(id_milho), "2027-02-12")
        self.repo.abrir_ciclo(codigo, "Feijão", "2027-02-13")
        feijao, milho = self.ciclos(codigo)
        self.assertEqual((feijao.cultura, milho.cultura, milho.encerramento),
                         ("Feijão", "Milho", date(2027, 2, 12)))
        self.assertIsNone(feijao.encerramento)
        self.assertEqual(next(t.cultura_atual for t, _ in self.repo.safra() if t.codigo == codigo),
                         "Feijão")

    def test_regras_de_area_datas_e_reenvio(self):
        for area in ("0", "-1", "1e2", "4,223", "NaN", "1000000"):
            with self.subTest(area=area), self.assertRaisesRegex(ValueError, "área positiva"):
                self.repo.cadastrar_talhao("Norte", area)
        with self.assertRaisesRegex(ValueError, "nome do talhão"):
            self.repo.cadastrar_talhao(" ", "4")
        with self.assertRaisesRegex(ValueError, "Talhão não encontrado"):
            self.repo.abrir_ciclo("inexistente", "Milho", "2026-10-10")
        with self.assertRaisesRegex(ValueError, "data válida"):
            self.repo.abrir_ciclo("A", "Milho", "2026-02-30")
        self.repo.abrir_ciclo("A", "Milho", "2026-10-10")
        milho = str(self.ciclos("A")[0].id)
        with self.assertRaisesRegex(ValueError, "Encerre"):
            self.repo.abrir_ciclo("A", "Feijão", "2027-02-13")
        with self.assertRaisesRegex(ValueError, "anteceder o plantio"):
            self.repo.encerrar_ciclo("A", milho, "2026-10-09")
        self.repo.encerrar_ciclo("A", milho, "2027-02-12")
        with self.assertRaisesRegex(ValueError, "anteceder o encerramento"):
            self.repo.abrir_ciclo("A", "Feijão", "2027-02-11")
        self.repo.abrir_ciclo("A", "Feijão", "2027-02-12")
        with self.assertRaisesRegex(ValueError, "não está mais aberto"):
            self.repo.encerrar_ciclo("A", milho, "2027-02-14")
        self.assertIsNone(self.ciclos("A")[0].encerramento)

    def test_aberturas_concorrentes_nao_criam_dois_ciclos(self):
        def tentar(cultura):
            try:
                self.repo.abrir_ciclo("A", cultura, "2026-10-10")
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            resultados = list(pool.map(tentar, ("Milho", "Feijão")))
        self.assertEqual(sorted(resultados), [False, True])
        self.assertEqual(len(self.ciclos("A")), 1)

    def test_formularios_http(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), criar_app(self.repo, "demo")) as servidor:
            thread = Thread(target=servidor.serve_forever, daemon=True)
            thread.start()
            raiz = f"http://127.0.0.1:{servidor.server_port}"
            try:
                with urlopen(raiz, timeout=3) as resposta:
                    token = re.search(r'name="token" value="([^"]+)"', resposta.read().decode())[1]

                def postar(rota, **dados):
                    return urlopen(Request(raiz + rota, data=urlencode(dados).encode()), timeout=3)

                with self.assertRaises(HTTPError) as negado:
                    postar("/talhoes", token="incorreto", nome="Negado", area="1")
                self.assertEqual(negado.exception.code, 403)
                with postar("/talhoes", token=token, nome="Norte & Sul", area="4,25") as resposta:
                    html = resposta.read().decode()
                self.assertIn("Norte &amp; Sul", html)
                codigo = next(t.codigo for t, _ in self.repo.historico_safras() if t.nome == "Norte & Sul")
                with postar("/ciclos/abrir", token=token, codigo=codigo, cultura="Milho",
                            plantio="2026-10-10") as resposta:
                    self.assertIn("Em andamento", resposta.read().decode())
                with postar("/ciclos/encerrar", token=token, codigo=codigo,
                            ciclo_id=self.ciclos(codigo)[0].id, encerramento="2027-02-12") as resposta:
                    self.assertIn("12/02/2027</td><td>Encerrado", resposta.read().decode())
                with postar("/ciclos/abrir", token=token, codigo=codigo, cultura="Feijão",
                            plantio="2027-02-13") as resposta:
                    html = resposta.read().decode()
                self.assertIn("Feijão</td><td>13/02/2027", html)
                self.assertIn("Milho</td><td>10/10/2026</td>", html)
            finally:
                servidor.shutdown()
                thread.join(timeout=3)
