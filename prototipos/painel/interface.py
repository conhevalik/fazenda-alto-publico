"""Renderiza a visão geral da fazenda no servidor Python."""

from html import escape


ESTILO = """
:root { color-scheme: dark; --fundo:#14231b; --superficie:#1c3025; --borda:#344e3d;
  --texto:#edf3e8; --sub:#bbcdbe; --verde:#c0e39e; --dourado:#f0c485; }
* { box-sizing:border-box; }
body { margin:0; background:var(--fundo); color:var(--texto); font:1rem/1.5 system-ui,sans-serif; }
main, .barra { max-width:80rem; margin:auto; padding:1rem clamp(1rem, 4vw, 3rem); }
header { border-bottom:1px solid var(--borda); background:var(--superficie); }
.barra, nav { display:flex; flex-wrap:wrap; align-items:center; gap:1rem; }
.barra { justify-content:space-between; }
a { color:var(--verde); text-underline-offset:.2em; }
a:focus-visible { outline:2px solid var(--dourado); outline-offset:4px; }
h1, h2, h3, p, dl, dd { margin:0; }
h1 { font-size:clamp(1.8rem,5vw,2.7rem); line-height:1.12; letter-spacing:-.04em; }
h2 { font-size:1.35rem; margin-bottom:.65rem; }
h3 { font-size:1.05rem; }
section { margin:1.75rem 0; }
.nota, dt { color:var(--sub); }
.nota { margin:.45rem 0 .85rem; }
.grade { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr)); gap:.75rem; }
.cartao, .tabela { background:var(--superficie); border:1px solid var(--borda); border-radius:.75rem; }
.cartao { padding:1rem; }
.cartao dl { display:grid; gap:.4rem; margin:.45rem 0; }
.cartao dl div { display:flex; justify-content:space-between; gap:.6rem; }
.cartao p { margin:.55rem 0 0; }
.metricas { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr)); gap:.65rem; }
.metricas dt { font-size:.87rem; }
.metricas dd { font-size:1.25rem; font-weight:700; font-variant-numeric:tabular-nums; }
.tabela { overflow:auto; }
table { width:100%; border-collapse:collapse; text-align:left; }
th, td { padding:.6rem .85rem; border-bottom:1px solid var(--borda); }
thead { background:#274433; }
tbody tr:last-child th, tbody tr:last-child td { border-bottom:0; }
.alerta { color:var(--dourado); }
.acao { display:inline-block; margin-top:.75rem; font-weight:650; }
.controles { display:flex; flex-wrap:wrap; gap:.65rem; margin:.85rem 0; }
.controles button { padding:.6rem .9rem; border:1px solid var(--verde); border-radius:.5rem;
  background:var(--superficie); color:var(--verde); font:inherit; font-weight:650; cursor:pointer; }
.controles button:focus-visible { outline:2px solid var(--dourado); outline-offset:3px; }
.controles button:disabled { opacity:.65; cursor:default; }
"""


def texto(valor):
    return escape("Sem leitura" if valor is None else str(valor))


def numero(valor, unidade=""):
    if valor is None:
        return "Sem leitura"
    formatado = f"{valor:,.2f}".rstrip("0").rstrip(".")
    formatado = formatado.translate(str.maketrans(",.", ".,"))
    return f"{formatado}{unidade}"


def tabela(rotulos, linhas, descricao):
    colunas = "".join(f'<th scope="col">{texto(rotulo)}</th>' for rotulo in rotulos)
    corpo = "".join(
        f'<tr><th scope="row">{linha[0]}</th>'
        + "".join(f"<td>{valor}</td>" for valor in linha[1:]) + "</tr>"
        for linha in linhas
    )
    if not corpo:
        return "<p>Sem dados disponíveis.</p>"
    return f'<div class="tabela" tabindex="0" role="region" aria-label="{texto(descricao)}"><table><thead><tr>{colunas}</tr></thead><tbody>{corpo}</tbody></table></div>'


def metricas(pares):
    return '<dl class="metricas">' + "".join(
        f'<div class="cartao"><dt>{texto(rotulo)}</dt><dd>{texto(valor)}</dd></div>'
        for rotulo, valor in pares
    ) + "</dl>"


def cartao_talhao(talhao):
    indicadores = (
        ("Umidade do solo", numero(talhao["umidade_pct"], "%")),
        ("Estrutura (VESS)", numero(talhao["vess"])),
        ("pH em CaCl₂", numero(talhao["ph"])),
        ("P-resina", numero(talhao["fosforo_mg_dm3"], " mg/dm³")),
        ("Potássio", numero(talhao["potassio_mmolc_dm3"], " mmolc/dm³")),
        ("Saturação por bases", numero(talhao["saturacao_bases_pct"], "%")),
    )
    leituras = "".join(
        f"<div><dt>{rotulo}</dt><dd>{texto(valor)}</dd></div>" for rotulo, valor in indicadores
    )
    return f"""<article class="cartao">
      <h3>Talhão {texto(talhao['id'])}</h3><p><strong>{texto(talhao['cultura'])}</strong></p>
      <dl>{leituras}</dl>
      <p><strong>Candidata à rotação</strong><br>{texto(talhao['rotacao'])}</p>
      <p class="nota">{texto(talhao['acao'])}</p>
      <p><a href="/solo#talhao-{texto(talhao['id'])}">Ver manejo do talhão {texto(talhao['id'])}</a></p>
    </article>"""


def secao_plantio(plantio, erro):
    valores = metricas((
        ("Área plantada", f"{numero(plantio['area_ha'])} de {numero(plantio['meta_ha'], ' ha')}"),
        ("Sementes a bordo", numero(plantio["sementes_kg"], " kg")),
        ("Diesel a bordo", numero(plantio["diesel_l"], " L")),
        ("Sementes no depósito", numero(plantio["sementes_deposito_kg"], " kg")),
        ("Diesel no depósito", numero(plantio["diesel_deposito_l"], " L")),
        ("Sementes consumidas", numero(plantio["sementes_consumidas_kg"], " kg")),
        ("Diesel consumido", numero(plantio["diesel_consumido_l"], " L")),
    ))
    eventos = "".join(f"<li>{texto(evento)}</li>" for evento in plantio["historico"])
    historico = f"<ol>{eventos}</ol>" if eventos else '<p class="nota">Nenhuma movimentação registrada.</p>'
    aviso = f'<p class="alerta nota" role="alert">{texto(erro)}</p>' if erro else ""
    concluido = plantio["area_ha"] >= plantio["meta_ha"]
    controles = "" if concluido else f"""<form class="controles" method="post" action="/painel/plantio#plantio">
      <input type="hidden" name="versao" value="{texto(plantio['versao'])}">
      <button type="submit" name="acao" value="abastecer">Abastecer a semeadora</button>
      <button type="submit" name="acao" value="plantar">Plantar próxima etapa</button>
    </form>"""
    return f"""<section id="plantio" aria-labelledby="titulo-plantio">
    <h2 id="titulo-plantio">Plantio simulado no talhão A</h2>
    <p class="nota">Abasteça a semeadora e avance o plantio. Nesta simulação, os insumos movimentados são sementes e diesel.</p>
    <p class="nota"><strong>{texto(plantio['estado'])}</strong></p>
    {aviso}{valores}{controles}
    <details{" open" if eventos else ""}><summary>Histórico de movimentações</summary>{historico}</details>
    </section>"""


def renderizar(painel, clima, erro_plantio=None):
    """Mostra observações regionais e dados simulados com unidades explícitas."""
    valores_clima = metricas((
        ("Temperatura", numero(clima["temperatura_c"], " °C")),
        ("Umidade do ar", numero(clima["umidade_ar_pct"], "%")),
        ("Precipitação", numero(clima["precipitacao_mm"], " mm")),
    ))
    previsao = tabela(("Dia", "Mínima", "Máxima", "Chance de chuva"), (
        (texto(dia["dia"]), numero(dia["min_c"], " °C"), numero(dia["max_c"], " °C"),
         numero(dia["chuva_pct"], "%"))
        for dia in clima["previsao"]
    ), "Previsão regional")
    talhoes = "".join(cartao_talhao(talhao) for talhao in painel["talhoes"])
    estoque = tabela(("Insumo", "Saldo", "Mínimo", "Situação"), (
        (texto(item["insumo"]), f"{numero(item['quantidade'])} {texto(item['unidade'])}",
         f"{numero(item['minimo'])} {texto(item['unidade'])}",
         '<strong class="alerta">Abaixo do mínimo</strong>'
         if item["quantidade"] < item["minimo"] else "Dentro do limite")
        for item in painel["estoque"]
    ), "Estoque de insumos")
    maquinas = tabela(("Máquina", "Estado", "Combustível", "Insumo a bordo", "Saldo a bordo"), (
        (texto(item["nome"]), texto(item["estado"]),
         f"{numero(item['combustivel_l'], ' L')} / {numero(item['capacidade_l'], ' L')}",
         texto(item["insumo"]),
         numero(item["quantidade"], f" {texto(item['unidade'] or '')}"))
        for item in painel["maquinas"]
    ), "Telemetria de máquinas")
    colheita = painel["colheita"]
    totais = metricas((
        ("Colhido", numero(colheita["colhido_kg"], " kg")),
        ("No armazém", numero(colheita["armazenado_kg"], " kg")),
        ("Espera pela carreta", numero(colheita["espera_min"], " min")),
        ("Viagens", numero(colheita["viagens"])),
    ))
    horario = f" · {texto(clima['horario'])}" if clima["horario"] else ""
    plantio = secao_plantio(painel["plantio"], erro_plantio) if "plantio" in painel else ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Visão geral da fazenda · Fazenda Alto</title>
<style>{ESTILO}</style>
</head>
<body>
<header><div class="barra"><strong>Fazenda Alto</strong><nav aria-label="Navegação principal">
<a href="/">Maquete 3D</a><a href="/monitoramento.html">Monitorar colheita</a>
{'<a href="#plantio">Simular plantio</a>' if plantio else ''}
<a href="/solo">Análises de solo</a><a href="/painel">Atualizar painel</a>
</nav></div></header>
<main>
<h1>Visão geral da fazenda</h1>
{plantio}
<section aria-labelledby="titulo-clima">
<h2 id="titulo-clima">Tempo em {texto(clima['local'])}</h2>
<p class="nota">{texto(clima['fonte'])}{horario}</p>{valores_clima}
<h3 style="margin:.85rem 0 .45rem">Próximos dias</h3>{previsao}
</section>
<section aria-labelledby="titulo-talhoes">
<h2 id="titulo-talhoes">Talhões, solo e rotação</h2>
<p class="nota">Dados simulados. As opções de rotação dependem da época, do solo, da disponibilidade de água e de validação agronômica.</p>
<p><a href="/solo">Consultar relatórios e janelas de manejo</a></p>
<div class="grade">{talhoes}</div>
</section>
<section aria-labelledby="titulo-estoque">
<h2 id="titulo-estoque">Estoque de insumos da fazenda</h2>
<p class="nota">Saldos registrados no depósito. <a href="/estoque">Abrir controle de estoque</a></p>{estoque}
</section>
<section aria-labelledby="titulo-maquinas">
<h2 id="titulo-maquinas">Máquinas</h2>
<p class="nota">Telemetria simulada de combustível e insumos a bordo.</p>{maquinas}
</section>
<section aria-labelledby="titulo-analise">
<h2 id="titulo-analise">Análise da colheita</h2>
<p class="nota">Totais da colheita simulada no talhão A.</p>{totais}
<a class="acao" href="/painel/power-bi.csv" download>Exportar dados para Power BI</a>
</section>
</main></body></html>"""
