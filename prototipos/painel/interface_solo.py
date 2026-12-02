"""Renderiza o histórico de análises e o plano de manejo do solo."""

from urllib.parse import quote

from prototipos.painel.interface import ESTILO, tabela, texto


def _atalhos(talhoes):
    return "".join(
        f'<a href="#talhao-{texto(talhao)}">Talhão {texto(talhao)}</a>' for talhao in talhoes
    )


def _secao_talhao(talhao, dados):
    melhorias = tabela(
        ("Melhoria indicada", "Melhor momento"),
        ((texto(acao), texto(janela)) for acao, janela in dados["melhorias"]),
        f"Melhorias e épocas de aplicação no talhão {talhao}",
    )
    identificador = texto(talhao)
    return f"""<section id="talhao-{identificador}" aria-labelledby="titulo-{identificador}">
<h2 id="titulo-{identificador}">Talhão {identificador}</h2>
<p class="nota">{texto(dados["diagnostico"])}</p>
{melhorias}
<h3>Quando fazer nova análise</h3>
<p class="nota">{texto(dados["reanalise"])}</p>
</section>"""


def renderizar_solo(talhoes, relatorios):
    """Mostra os documentos das análises e os próximos passos por talhão."""
    documentos = "".join(
        f'<article class="cartao"><h3><a href="/solo/relatorios/{quote(arquivo, safe="")}">'
        f'{texto(titulo)}</a></h3><p class="nota">{texto(data)}</p></article>'
        for arquivo, titulo, data in relatorios
    )
    secoes = "".join(_secao_talhao(talhao, dados) for talhao, dados in talhoes.items())
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Análises de solo · Fazenda Alto</title>
<style>{ESTILO}
section > .tabela + h3 {{ margin-top:1rem; }}
</style>
</head>
<body>
<header><div class="barra"><strong>Fazenda Alto</strong><nav aria-label="Navegação principal">
<a href="/painel">Visão geral da fazenda</a>
</nav></div></header>
<main>
<h1>Análises de solo</h1>
<p class="nota">Resultados e janelas de manejo do cenário simulado. Aplicações no campo e o
  calendário de reamostragem exigem validação do responsável técnico.</p>
<nav aria-label="Nesta página"><a href="#relatorios">Relatórios e datas</a>{_atalhos(talhoes)}</nav>
<section id="relatorios" aria-labelledby="titulo-relatorios">
<h2 id="titulo-relatorios">Relatórios e datas</h2>
<div class="grade">{documentos}</div>
</section>
{secoes}
</main></body></html>"""
