"""Servidor local de demonstração: python3 -m gestao --modo maquete."""
import argparse
import csv
import io
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .cliente_estoque import ClienteEstoque, EstoqueIndisponivel
from .dominio import PlanejadorSafra
from .interface import pagina, painel
from .maquete import RepositorioMaquete
from .repositorios import RepositorioDemo, RepositorioMySQL


def csv_bytes(cabecalho, linhas):
    saida = io.StringIO(newline="")
    csv.writer(saida).writerows([cabecalho, *linhas])
    return saida.getvalue().encode("utf-8-sig")


def criar_app(repo, modo, *, porta_api_estoque=8002):
    rotulos = {
        "demo": "Demonstração local • dados fictícios em memória",
        "mysql": "Ambiente local MySQL • não é uma instalação para clientes",
        "maquete": "Teste integrado com a maquete • dados simulados",
    }
    token = secrets.token_urlsafe(32)
    planejador = PlanejadorSafra()
    fonte_estoque = ClienteEstoque(porta_api_estoque) if modo == "maquete" else repo
    formularios = {
        "/estoque": (("codigo", "tipo", "quantidade"), repo.movimentar, "#estoque"),
        "/talhoes": (("nome", "area"), repo.cadastrar_talhao, "#talhoes"),
        "/ciclos/abrir": (("codigo", "cultura", "plantio"), repo.abrir_ciclo, "#talhoes"),
        "/ciclos/encerrar": (("codigo", "ciclo_id", "encerramento"), repo.encerrar_ciclo, "#talhoes"),
    }

    class App(BaseHTTPRequestHandler):
        def enviar(self, corpo, tipo, status=200, nome=None):
            if isinstance(corpo, str):
                corpo = corpo.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", tipo + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(corpo)))
            if nome:
                self.send_header("Content-Disposition", f'attachment; filename="{nome}"')
            self.end_headers()
            self.wfile.write(corpo)

        def falha_dados(self):
            mensagem = ("Confira se o servidor da maquete está rodando."
                        if modo == "maquete" else "Confira as configurações do banco local.")
            self.enviar(pagina("Dados indisponíveis", "<h2>Dados indisponíveis</h2><p>"
                               + mensagem + "</p>", rotulos[modo]), "text/html", 503)

        def retrato_safra(self):
            return [(t, [planejador.avaliar(t, c) for c in cs]) for t, cs in repo.safra()]

        def home(self, status=200, erro=None, talhao_solo=None):
            try:
                try:
                    itens = fonte_estoque.estoque()
                except EstoqueIndisponivel:
                    itens = None
                safra = self.retrato_safra()
                historico = repo.historico_safras()
                amostras_solo = (repo.amostras_solo_simuladas(talhao_solo)
                                 if modo == "mysql" else None)
                colheita = repo.colheita() if modo == "maquete" else None
            except Exception as exc:
                self.log_error("Falha de dados: %s", type(exc).__name__)
                return self.falha_dados()
            self.enviar(painel(itens, safra, rotulos[modo], token=token,
                              editavel=modo != "maquete", colheita=colheita,
                              historico=historico, temporario=modo != "mysql",
                              via_api=modo == "maquete", erro=erro,
                              amostras_solo=amostras_solo, talhao_solo=talhao_solo),
                        "text/html", status)

        def do_GET(self):
            if self.path == "/estoque/atualizar" and modo == "maquete":
                # Um fragmento sozinho só rola a página; esta rota refaz a navegação.
                self.send_response(303)
                self.send_header("Location", "/#estoque")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            caminho, _, consulta = self.path.partition("?")
            if caminho == "/" and modo == "mysql":
                try:
                    escolhas = parse_qs(consulta, keep_blank_values=True,
                                        max_num_fields=8).get("talhao_solo", [""])
                except ValueError:
                    escolhas = []
                if len(escolhas) != 1 or escolhas[0] not in {"", "A", "B", "C"}:
                    return self.enviar("Escolha Todos, A, B ou C.", "text/plain", 400)
                return self.home(talhao_solo=escolhas[0] or None)
            if self.path == "/":
                return self.home()
            if self.path not in {"/bi/estoque.csv", "/bi/safra.csv"}:
                return self.send_error(404)
            try:
                if self.path == "/bi/estoque.csv":
                    dados = csv_bytes(("codigo", "nome", "unidade", "saldo", "minimo", "repor"),
                                      [(i.codigo, i.nome, i.unidade, i.saldo, i.minimo, int(i.baixo))
                                       for i in fonte_estoque.estoque()])
                else:
                    dados = csv_bytes(("talhao", "area_ha", "cultura_atual",
                                       "opcao", "estado", "motivos"),
                                      [(t.codigo, t.area_ha, t.cultura_atual, a.candidato.cultura,
                                        a.estado, "; ".join(a.motivos))
                                       for t, opcoes in self.retrato_safra() for a in opcoes])
            except EstoqueIndisponivel:
                return self.enviar("API de estoque indisponível.", "text/plain", 503)
            except Exception as exc:
                self.log_error("Falha de exportação: %s", type(exc).__name__)
                return self.falha_dados()
            self.enviar(dados, "text/csv", nome=self.path.rsplit("/", 1)[-1])

        def do_POST(self):
            if self.path not in formularios:
                return self.send_error(404)
            if modo == "maquete" and self.path == "/estoque":
                return self.send_error(405)
            chaves, executar, ancora = formularios[self.path]
            if self.headers.get_content_type() != "application/x-www-form-urlencoded":
                return self.send_error(415)
            try:
                tam = int(self.headers.get("Content-Length", 0))
                if not 0 < tam <= 4096:
                    raise ValueError("Solicitação inválida.")
                campos = parse_qs(self.rfile.read(tam).decode(), keep_blank_values=True,
                                   max_num_fields=1 + len(chaves), errors="strict")
                if set(campos) != {"token", *chaves} or any(
                    len(v) != 1 for v in campos.values()
                ):
                    raise ValueError("Preencha os campos do formulário.")
                if not secrets.compare_digest(campos["token"][0].encode(), token.encode()):
                    return self.send_error(403)
                executar(*(campos[k][0] for k in chaves))
            except ValueError as erro:
                return self.home(400, str(erro))
            except Exception as exc:
                self.log_error("Falha ao salvar formulário: %s", type(exc).__name__)
                return self.falha_dados()
            self.send_response(303)
            self.send_header("Location", "/" + ancora)
            self.send_header("Content-Length", "0")
            self.end_headers()

    return App


def main():
    cli = argparse.ArgumentParser(description="App local de gestão da Fazenda Alto")
    cli.add_argument("--modo", choices=("demo", "mysql", "maquete"), default="demo")
    cli.add_argument("--porta", type=int, default=8001)
    cli.add_argument("--porta-api-estoque", type=int, default=8002,
                     help="Porta da API de estoque local usada no modo maquete")
    args = cli.parse_args()
    repo = {"demo": RepositorioDemo, "mysql": RepositorioMySQL.do_ambiente,
            "maquete": RepositorioMaquete}[args.modo]()
    handler = criar_app(repo, args.modo, porta_api_estoque=args.porta_api_estoque)
    with ThreadingHTTPServer(("127.0.0.1", args.porta), handler) as servidor:
        print(f"Fazenda Alto: http://127.0.0.1:{args.porta}/ ({args.modo})", flush=True)
        servidor.serve_forever()


if __name__ == "__main__":
    main()
