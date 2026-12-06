"""Testes HTTP da API local de estoque."""
import unittest
from decimal import Decimal

try:
    import fastapi
    import httpx
except ModuleNotFoundError as erro:
    if erro.name not in {"fastapi", "httpx"}:
        raise
    httpx = None

from gestao.dominio import Insumo
from gestao.repositorios import RepositorioDemo


@unittest.skipIf(httpx is None, "Instale gestao/requirements-api.txt para testar a API.")
class TestAPIEstoque(unittest.IsolatedAsyncioTestCase):
    def cliente(self, repo):
        from gestao.api import criar_api
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=criar_api(repo)),
                                 base_url="http://testserver")

    async def test_lista_preserva_quantidade_e_regra_de_reposicao(self):
        class Fonte:
            def estoque(self):
                return [Insumo("A1", "Adubo", "kg", Decimal("25.125"), Decimal("25.125"))]

        async with self.cliente(Fonte()) as cliente:
            resposta = await cliente.get("/estoque")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.headers["Cache-Control"], "no-store")
        self.assertEqual(resposta.json(), [{"codigo": "A1", "nome": "Adubo",
                          "unidade": "kg", "saldo": "25.125", "minimo": "25.125",
                          "repor": True}])

    async def test_demo_e_api_nao_edita_o_estoque(self):
        async with self.cliente(RepositorioDemo()) as cliente:
            antes = await cliente.get("/estoque")
            self.assertEqual(antes.status_code, 200)
            self.assertTrue(antes.json())
            self.assertEqual((await cliente.post("/estoque", json={"saldo": 0})).status_code, 405)
            self.assertEqual(antes.json(), (await cliente.get("/estoque")).json())
            self.assertEqual((await cliente.get("/docs")).status_code, 200)

    async def test_estoque_vazio(self):
        class Fonte:
            def estoque(self):
                return []

        async with self.cliente(Fonte()) as cliente:
            resposta = await cliente.get("/estoque")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), [])

    async def test_fonte_indisponivel_sem_expor_detalhes(self):
        class Fonte:
            def estoque(self):
                raise ConnectionError("Detalhe interno")

        async with self.cliente(Fonte()) as cliente:
            resposta = await cliente.get("/estoque")

        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.headers["Cache-Control"], "no-store")
        self.assertNotIn("Detalhe interno", resposta.text)
