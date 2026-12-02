"""Página de controle do depósito renderizada no servidor."""

from prototipos.painel.interface import ESTILO, tabela, texto


ESTILO_FORMULARIO = """
.formulario-estoque label { display:grid; align-content:start; gap:.3rem; }
.formulario-estoque input, .formulario-estoque select {
  width:100%; padding:.6rem; border:1px solid var(--borda); border-radius:.4rem;
  background:var(--fundo); color:var(--texto); font:inherit;
}
.formulario-estoque :focus-visible { outline:2px solid var(--dourado); outline-offset:2px; }
"""

TIPOS = {
    "entrada": "Entrada por recebimento",
    "saida": "Saída para uso",
    "ajuste": "Ajuste por contagem física",
    "inicial": "Saldo inicial",
    "plantio": "Abastecimento da semeadora",
}


def _quantidade(valor, unidade, *, movimentacao=False):
    sinal = "+" if movimentacao and valor > 0 else ""
    quantidade = f"{valor:,.3f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))
    return f"{sinal}{quantidade} {texto(unidade)}"


def _opcao(valor, rotulo, selecionado):
    atributo = " selected" if valor == selecionado else ""
    return f'<option value="{texto(valor)}"{atributo}>{texto(rotulo)}</option>'


def _formulario(itens, chave, campos):
    operacoes = "".join(
        _opcao(tipo, TIPOS[tipo], campos.get("tipo")) for tipo in ("entrada", "saida", "ajuste")
    )
    insumos = "".join(
        _opcao(item["insumo"], f"{item['insumo']} ({item['unidade']})", campos.get("insumo"))
        for item in itens
    )
    return f"""<form class="cartao formulario-estoque" method="post" action="/estoque">
      <input type="hidden" name="chave" value="{texto(chave)}">
      <div class="grade">
        <label>Tipo de movimentação <select name="tipo" required>{operacoes}</select></label>
        <label>Insumo <select name="insumo" required>{insumos}</select></label>
        <label>Quantidade na unidade do insumo
          <input name="quantidade" inputmode="decimal" maxlength="20"
            value="{texto(campos.get('quantidade', ''))}" aria-describedby="ajuda-quantidade" required>
        </label>
        <label>Operador
          <input name="operador" maxlength="80" value="{texto(campos.get('operador', ''))}" required>
        </label>
        <label>Documento ou motivo
          <input name="referencia" maxlength="160" value="{texto(campos.get('referencia', ''))}" required>
        </label>
        <label>Lote (opcional)
          <input name="lote" maxlength="80" value="{texto(campos.get('lote', ''))}">
        </label>
      </div>
      <p id="ajuda-quantidade" class="nota">Na entrada ou saída, informe a quantidade movimentada.
        No ajuste, informe o total encontrado na contagem física, inclusive zero.</p>
      <div class="controles"><button type="submit">Registrar movimentação</button></div>
    </form>"""


def renderizar_estoque(estoque, chave, erro=None, *, campos=None):
    """Mostra a posição do depósito, o formulário e o histórico de movimentações."""
    itens = estoque["itens"]
    saldos = tabela(
        ("Insumo", "Saldo disponível", "Mínimo", "Situação"),
        (
            (
                texto(item["insumo"]),
                _quantidade(item["quantidade"], item["unidade"]),
                _quantidade(item["minimo"], item["unidade"]),
                '<strong class="alerta">Abaixo do mínimo</strong>'
                if item["quantidade"] < item["minimo"] else "Dentro do limite",
            )
            for item in itens
        ),
        "Saldos do depósito",
    )
    historico = tabela(
        ("Data", "Tipo", "Insumo", "Variação", "Operador", "Documento ou motivo", "Lote"),
        (
            (
                texto(mov["data"]), texto(TIPOS.get(mov["tipo"], mov["tipo"])), texto(mov["insumo"]),
                _quantidade(mov["quantidade"], mov["unidade"], movimentacao=True),
                texto(mov["operador"]), texto(mov["referencia"]), texto(mov["lote"] or "—"),
            )
            for mov in estoque["historico"]
        ),
        "Histórico de movimentações",
    )
    aviso = f'<p class="alerta nota" role="alert">{texto(erro)}</p>' if erro else ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Depósito de insumos · Fazenda Alto</title>
<style>{ESTILO}{ESTILO_FORMULARIO}</style>
</head>
<body>
<header><div class="barra"><strong>Fazenda Alto</strong><nav aria-label="Navegação principal">
<a href="/painel">Visão geral da fazenda</a><a href="/painel#plantio">Simular plantio</a>
</nav></div></header>
<main>
<h1>Depósito de insumos</h1>
<p class="nota">Simulação local. A identificação do operador é informada no registro.
  O lote é uma referência da movimentação.</p>
<section aria-labelledby="titulo-saldos">
<h2 id="titulo-saldos">Saldos atuais</h2>
{saldos}
</section>
<section aria-labelledby="titulo-registro">
<h2 id="titulo-registro">Registrar movimentação</h2>
<p class="nota">Registre a nota fiscal ao receber uma compra, a ordem de serviço ao retirar
  insumos e o motivo ao conciliar o saldo com a contagem física.</p>
{aviso}
{_formulario(itens, chave, campos or {})}
</section>
<section aria-labelledby="titulo-historico">
<h2 id="titulo-historico">Histórico do depósito</h2>
{historico}
</section>
</main></body></html>"""
