"""Executa o firmware do Wokwi com periféricos virtuais e serve a maquete local."""

import builtins
import json
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock, Thread
from time import monotonic
from types import SimpleNamespace
from urllib.parse import parse_qs
from uuid import uuid4

from prototipos.maquinas.monitoramento import montar_monitoramento
from prototipos.maquinas.plantio import PlantioPersistente
from prototipos.painel.clima import ClimaRegional
from prototipos.painel.dados import montar_painel
from prototipos.painel.estoque import Estoque
from prototipos.painel.exportacao import exportar_csv
from prototipos.painel.interface import renderizar
from prototipos.painel.interface_estoque import renderizar_estoque
from prototipos.painel.interface_solo import renderizar_solo
from prototipos.painel.solo import RELATORIOS, TALHOES_SOLO


FIRMWARE = Path(__file__).with_name("main.py")
MAQUETE = FIRMWARE.parents[2] / "simulador"
ENTRADAS = {34: "umidade_a", 35: "umidade_b", 32: "nivel"}


class ReiniciarFirmware(Exception):
    """Solicita reinicialização no limite entre ciclos."""


class Irrigacao:
    def __init__(self):
        self.lock = Lock()
        self.reiniciar = Event()
        self.entradas = {"umidade_a": 50.0, "umidade_b": 50.0, "nivel": 78.0}
        self.pinos = {}
        self.pulsos = {}
        self.parar = False
        self.travado = False
        self.mensagem = "Iniciando controlador"
        self.estado = {}
        self.publicar()

    def publicar(self):
        self.estado = {
            **self.entradas,
            "bomba": self.pinos.get(23) == 1,
            "valvula_a": self.pulsos.get(25, 0) >= 2_000_000,
            "valvula_b": self.pulsos.get(26, 0) >= 2_000_000,
            "travado": self.travado,
            "mensagem": self.mensagem,
        }

    def comandar(self, dados):
        if not isinstance(dados, dict) or not dados:
            raise ValueError("Envie pelo menos um comando.")
        if "acao" in dados:
            if len(dados) != 1 or dados["acao"] not in ("parar", "rearmar"):
                raise ValueError("Ação inválida.")
        elif any(
            nome not in self.entradas or type(valor) not in (float, int)
            or not 0 <= valor <= 100
            for nome, valor in dados.items()
        ):
            raise ValueError("As leituras devem estar entre 0 e 100.")
        with self.lock:
            acao = dados.get("acao")
            if acao == "parar":
                self.parar = True
            elif acao == "rearmar":
                self.reiniciar.set()
            else:
                self.entradas.update(dados)

    def executar(self):
        modelo = self

        class Pin:
            IN, OUT, PULL_UP = range(3)

            def __init__(self, numero, modo=None, pull=None, *, value=None):
                self.numero = numero
                if value is not None:
                    self.value(value)

            def value(self, valor=None):
                with modelo.lock:
                    if self.numero == 27:
                        pressionado = modelo.parar
                        modelo.parar = False
                        modelo.travado |= pressionado
                        return int(not pressionado)
                    if valor is not None:
                        modelo.pinos[self.numero] = valor
                    return modelo.pinos.get(self.numero, 0)

        class ADC:
            ATTN_11DB = 3

            def __init__(self, pino):
                self.entrada = ENTRADAS[pino.numero]

            def atten(self, valor):
                pass  # As entradas virtuais já são normalizadas.

            def read_u16(self):
                with modelo.lock:
                    return int(modelo.entradas[self.entrada] * 65535 / 100 + 0.5)

        class PWM:
            def __init__(self, pino, *, freq):
                self.numero = pino.numero

            def duty_ns(self, pulso):
                with modelo.lock:
                    modelo.pulsos[self.numero] = pulso

        def avancar(ms):
            with self.lock:
                self.publicar()
                # Resposta visual fictícia, em pontos percentuais por segundo.
                # Só há aplicação quando bomba e válvula estão acionadas.
                if self.estado["bomba"] and self.entradas["nivel"] > 0:
                    for setor in ("a", "b"):
                        if self.estado[f"valvula_{setor}"]:
                            chave = f"umidade_{setor}"
                            self.entradas[chave] = min(100, self.entradas[chave] + 1.8 * ms / 1000)
                            self.entradas["nivel"] = max(0, self.entradas["nivel"] - 0.8 * ms / 1000)
            if self.reiniciar.wait(ms / 1000):
                raise ReiniciarFirmware

        def registrar(mensagem):
            with self.lock:
                self.mensagem = mensagem.split(" | ", 1)[0]

        def importar(nome, *args, **kwargs):
            return perifericos[nome] if nome in perifericos else builtins.__import__(nome, *args, **kwargs)

        perifericos = {
            "machine": SimpleNamespace(Pin=Pin, ADC=ADC, PWM=PWM),
            "time": SimpleNamespace(
                sleep_ms=avancar,
                ticks_ms=lambda: int(monotonic() * 1000),
                ticks_add=lambda relogio, ms: relogio + ms,
                ticks_diff=lambda agora, prazo: agora - prazo,
            ),
        }
        codigo = compile(FIRMWARE.read_text(encoding="utf-8"), str(FIRMWARE), "exec")
        ambiente = {**vars(builtins), "__import__": importar, "print": registrar}
        while True:
            try:
                exec(codigo, {"__name__": "__main__", "__builtins__": ambiente})
            except ReiniciarFirmware:
                with self.lock:
                    self.reiniciar.clear()
                    self.travado = False
                    self.pinos.clear()
                    self.pulsos.clear()
                    self.mensagem = "Reiniciando controlador"
                    self.publicar()
            except Exception:
                with self.lock:
                    self.pinos.clear()
                    self.pulsos.clear()
                    self.mensagem = "FALHA DO CONTROLADOR"
                    self.publicar()
                raise


def servir():
    irrigacao = Irrigacao()
    monitoramento = montar_monitoramento()
    clima_regional = ClimaRegional()
    dados_locais = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    arquivo_estoque = Path(os.environ.get("FAZENDA_ALTO_ESTOQUE_DB") or dados_locais / "fazenda-alto" / "estoque.sqlite3")
    arquivo_estoque.parent.mkdir(parents=True, exist_ok=True)
    estoque = Estoque(arquivo_estoque)
    plantio = PlantioPersistente(estoque)
    raiz = MAQUETE.parent
    relatorios_solo = {}
    for arquivo, _, _ in RELATORIOS:
        caminho = raiz / arquivo
        relatorios_solo[f"/solo/relatorios/{arquivo}"] = (
            caminho if caminho.is_file() else raiz / "relatorios" / arquivo
        )

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(MAQUETE), **kwargs)

        def responder(self, dados, tipo, codigo=HTTPStatus.OK, *, nome=None):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(dados)))
            if nome:
                self.send_header("Content-Disposition", f'attachment; filename="{nome}"')
            self.end_headers()
            self.wfile.write(dados)

        def resposta_json(self, conteudo, codigo=HTTPStatus.OK):
            self.responder(json.dumps(conteudo).encode(), "application/json; charset=utf-8", codigo)

        def responder_painel(self, erro_plantio=None):
            with irrigacao.lock:
                estado = dict(irrigacao.estado)
            painel = montar_painel(estado, monitoramento, plantio.retrato())
            clima = clima_regional.consultar()
            if self.path == "/painel/power-bi.csv":
                return self.responder(
                    exportar_csv(painel, clima), "text/csv; charset=utf-8",
                    nome="fazenda-alto-power-bi.csv",
                )
            return self.responder(
                renderizar(painel, clima, erro_plantio=erro_plantio).encode("utf-8"),
                "text/html; charset=utf-8",
                HTTPStatus.BAD_REQUEST if erro_plantio else HTTPStatus.OK,
            )

        def responder_estoque(self, erro=None, campos=None):
            pagina = renderizar_estoque(estoque.retrato(), uuid4().hex, erro, campos=campos)
            return self.responder(
                pagina.encode("utf-8"), "text/html; charset=utf-8",
                HTTPStatus.BAD_REQUEST if erro else HTTPStatus.OK,
            )

        def do_GET(self):
            if self.path == "/solo":
                return self.responder(
                    renderizar_solo(TALHOES_SOLO, RELATORIOS).encode("utf-8"),
                    "text/html; charset=utf-8",
                )
            if self.path.startswith("/solo/relatorios/"):
                arquivo = relatorios_solo.get(self.path)
                if arquivo is None or not arquivo.is_file():
                    return self.send_error(HTTPStatus.NOT_FOUND)
                return self.responder(arquivo.read_bytes(), "image/png")
            if self.path == "/estoque":
                return self.responder_estoque()
            if self.path in ("/painel", "/painel/power-bi.csv"):
                return self.responder_painel()
            if self.path == "/api/colheita":
                return self.resposta_json(monitoramento)
            if self.path != "/api/irrigacao":
                return super().do_GET()
            with irrigacao.lock:
                estado = dict(irrigacao.estado)
            self.resposta_json(estado)

        def comandar_plantio(self):
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.send_error(HTTPStatus.FORBIDDEN)
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
                if not 0 < tamanho <= 1024:
                    raise ValueError("Envie uma solicitação válida.")
                campos = parse_qs(self.rfile.read(tamanho).decode(), max_num_fields=2)
                if set(campos) != {"acao", "versao"}:
                    raise ValueError("Informe a ação e a versão do plantio.")
                acao, = campos["acao"]
                versao, = campos["versao"]
                if not versao.isascii() or not versao.isdecimal():
                    raise ValueError("Versão inválida. Atualize o painel.")
                plantio.comandar(acao, int(versao))
            except ValueError as erro:
                return self.responder_painel(str(erro))
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", "/painel#plantio")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def comandar_estoque(self):
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.send_error(HTTPStatus.FORBIDDEN)
            campos = None
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
                if not 0 < tamanho <= 4096:
                    raise ValueError("Envie um formulário válido.")
                formulario = parse_qs(
                    self.rfile.read(tamanho).decode("utf-8"), keep_blank_values=True, max_num_fields=7,
                )
                esperados = {"tipo", "insumo", "quantidade", "operador", "referencia", "lote", "chave"}
                if set(formulario) != esperados or any(len(v) != 1 for v in formulario.values()):
                    raise ValueError("Revise os campos da movimentação.")
                campos = {nome: valores[0] for nome, valores in formulario.items()}
                estoque.registrar(**campos)
            except ValueError as erro:
                return self.responder_estoque(str(erro), campos)
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", "/estoque")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            if self.path == "/estoque":
                return self.comandar_estoque()
            if self.path == "/painel/plantio":
                return self.comandar_plantio()

            if self.path != "/api/irrigacao":
                return self.send_error(HTTPStatus.NOT_FOUND)
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
                if not 0 < tamanho <= 1024:
                    raise ValueError("Tamanho da solicitação inválido.")
                irrigacao.comandar(json.loads(self.rfile.read(tamanho)))
            except ValueError as erro:
                return self.resposta_json({"erro": str(erro)}, HTTPStatus.BAD_REQUEST)
            self.resposta_json({"ok": True}, HTTPStatus.ACCEPTED)

        def log_request(self, code="-", size="-"):
            if self.path != "/api/irrigacao" or int(code) >= 400:
                super().log_request(code, size)

    porta = int(os.environ.get("FAZENDA_MAQUETE_PORT", "8000"))
    with ThreadingHTTPServer(("127.0.0.1", porta), Handler) as servidor:
        Thread(target=irrigacao.executar, daemon=True).start()
        print(f"Fazenda Alto: http://127.0.0.1:{porta}/", flush=True)
        servidor.serve_forever()


if __name__ == "__main__":
    try:
        servir()
    except KeyboardInterrupt:
        pass
