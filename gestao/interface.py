"""HTML gerado no servidor; não depende de JavaScript."""

from datetime import datetime
from html import escape

ESTILO = """
*{box-sizing:border-box} body{margin:0;background:#f2f5ee;color:#233329;
font:16px/1.55 system-ui,sans-serif} header{background:#123d30;color:#fff}
.wrap,main{max-width:1100px;margin:auto;padding:24px} nav a{margin-right:18px;
color:inherit} h1,h2,h3{line-height:1.2} h1{margin:6px 0} section{margin:24px 0}
small{color:#426056} .tag{color:#b6dfba;text-transform:uppercase;letter-spacing:.08em;
font-weight:700} .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
gap:14px} .card,.panel{background:#fff;border:1px solid #d8e3d8;border-radius:14px;padding:16px}
.card strong{display:block;font-size:1.6rem} .scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;text-align:left} th,td{padding:10px 12px;
border-bottom:1px solid #e4ece1} .alerta{color:#8a3d05;font-weight:700}
input,select,button{font:inherit;padding:8px;border-radius:7px;border:1px solid #94ac9b;
max-width:100%} button{background:#24583d;color:#fff;cursor:pointer}
form{display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin-top:14px}
label{display:flex;flex-direction:column;gap:4px} .erro{background:#fff0d9;padding:12px}
.muted{color:#405a4b} footer a{margin-right:14px;color:#24583d}
"""


def texto(valor):
    return escape(str(valor), quote=True)


def numero(valor):
    decimal = format(valor, "f")
    return (decimal.rstrip("0").rstrip(".") if "." in decimal else decimal).replace(
        ".", ","
    )


def pagina(titulo, conteudo, modo, *, link_estoque="#estoque"):
    link_estoque = texto(link_estoque)
    return (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{texto(titulo)} | Fazenda Alto</title>"
        f'<style>{ESTILO}</style></head><body><header><div class="wrap">'
        '<div class="tag">Fazenda Alto • Gestão</div><h1>Central da fazenda</h1>'
        f'<p>{texto(modo)}</p><nav aria-label="Áreas"><a href="{link_estoque}">Estoque</a>'
        '<a href="#talhoes">Talhões e ciclos</a><a href="#safra">Próxima safra</a><a href="#colheita">Colheita</a>'
        "</nav></div></header><main>" + conteudo + "</main></body></html>"
    )


def campo_oculto(nome, valor):
    return f'<input type="hidden" name="{texto(nome)}" value="{texto(valor)}">'


def data_br(data):
    return data.strftime("%d/%m/%Y") if data else "—"


def secao_talhoes(historico, token, *, temporario):
    csrf = campo_oculto("token", token)
    nota = (
        "Alterações de talhões e ciclos ficam nesta sessão de teste; "
        "não alteram o simulador nem o MySQL."
        if temporario
        else "Os talhões e ciclos são salvos no MySQL local."
    )
    cards = []
    for talhao, ciclos in historico:
        codigo = campo_oculto("codigo", talhao.codigo)
        ativo = ciclos[0] if ciclos and ciclos[0].encerramento is None else None
        if ativo:
            formulario = (
                '<form method="post" action="/ciclos/encerrar">'
                + csrf
                + codigo
                + campo_oculto("ciclo_id", ativo.id)
                + "<label>Data de encerramento"
                f'<input type="date" name="encerramento" min="{ativo.plantio.isoformat()}" required></label>'
                "<button>Encerrar ciclo</button></form>"
            )
        else:
            minimo = f' min="{ciclos[0].encerramento.isoformat()}"' if ciclos else ""
            formulario = (
                '<form method="post" action="/ciclos/abrir">'
                + csrf
                + codigo
                + '<label>Cultura<input name="cultura" maxlength="100" required></label>'
                f'<label>Data de plantio<input type="date" name="plantio"{minimo} required></label>'
                "<button>Abrir ciclo</button></form>"
            )
        linhas = "".join(
            f"<tr><td>{texto(c.cultura)}</td><td>{data_br(c.plantio)}</td>"
            f"<td>{data_br(c.encerramento)}</td>"
            f"<td>{'Encerrado' if c.encerramento else 'Em andamento'}</td></tr>"
            for c in ciclos
        )
        tabela = (
            '<div class="scroll"><table><thead><tr><th>Cultura</th><th>Plantio</th>'
            "<th>Encerramento</th><th>Situação</th></tr></thead>"
            f"<tbody>{linhas}</tbody></table></div>"
            if linhas
            else '<p class="muted">Nenhum ciclo registrado.</p>'
        )
        cards.append(
            f'<article class="panel"><h3>{texto(talhao.nome)} • '
            f"{numero(talhao.area_ha)} ha</h3>{tabela}{formulario}</article>"
        )
    return (
        f'<section id="talhoes"><h2>Talhões e ciclos de safra</h2><p>{nota}</p>'
        '<div class="panel"><h3>Novo talhão</h3>'
        '<form method="post" action="/talhoes">'
        + csrf
        + '<label>Nome<input name="nome" maxlength="100" required></label>'
        '<label>Área (ha)<input name="area" inputmode="decimal" maxlength="9" '
        'placeholder="Ex.: 4,25" required></label>'
        "<button>Cadastrar talhão</button></form></div>" + "".join(cards) + "</section>"
    )


def painel(
    itens,
    safra,
    modo,
    *,
    token,
    editavel,
    historico,
    temporario,
    colheita=None,
    amostras_solo=None,
    talhao_solo=None,
    via_api=False,
    erro=None,
):
    disponivel = itens is not None
    itens = itens or []
    linhas_solo = []
    for _, codigo, _, _, ph, *_ in amostras_solo or []:
        ph_texto = f"{ph:.2f}".replace(".", ",")
        linhas_solo.append((codigo, ph_texto))
    total = len(itens) if disponivel else "—"
    avisos = sum(i.baixo for i in itens) if disponivel else "—"
    area = sum(t.area_ha for t, _ in safra)
    resumo = (
        '<section class="grid" aria-label="Resumo">'
        f'<div class="card"><small>Insumos</small><strong>{total}</strong></div>'
        f'<div class="card"><small>Estoque no mínimo ou abaixo</small><strong>{avisos}</strong></div>'
        f'<div class="card"><small>Área cadastrada</small><strong>{numero(area)} ha</strong></div>'
        "</section>"
    )
    linhas = "".join(
        f"<tr><td>{texto(i.nome)}</td><td>{numero(i.saldo)} {texto(i.unidade)}</td>"
        f"<td>{numero(i.minimo)} {texto(i.unidade)}</td>"
        + ('<td class="alerta">Repor</td>' if i.baixo else "<td>Regular</td>")
        + "</tr>"
        for i in itens
    )
    opcoes = "".join(
        f'<option value="{texto(i.codigo)}">{texto(i.nome)} ({texto(i.unidade)})</option>'
        for i in itens
    )
    formulario = (
        '<form method="post" action="/estoque"><input type="hidden" name="token" value="'
        + token
        + '">'
        f'<label>Insumo<select name="codigo">{opcoes}</select></label>'
        '<label>Movimento<select name="tipo"><option value="entrada">Entrada</option>'
        '<option value="saida">Saída</option></select></label>'
        '<label>Quantidade<input name="quantidade" inputmode="decimal" required maxlength="20"></label>'
        "<button>Registrar</button></form>"
        if editavel and itens
        else '<p class="muted">Modo de teste: registre os movimentos na maquete para vê-los aqui.</p>'
    )
    consulta = ""
    if via_api:
        hora = datetime.now().astimezone().strftime("%H:%M:%S")
        confirmacao = f" Última consulta: {hora}." if disponivel else ""
        consulta = (
            '<p class="muted">Fonte do estoque: API REST · GET /estoque. '
            '<a href="/estoque/atualizar">Atualizar estoque</a>.'
            f"{confirmacao}</p>"
        )
    estoque = (
        '<section id="estoque"><h2>Estoque de insumos</h2><div class="panel">'
        + consulta
        + (
            '<div class="scroll"><table><thead><tr><th>Insumo</th><th>Saldo</th>'
            "<th>Mínimo</th><th>Situação</th></tr></thead>"
            f"<tbody>{linhas or '<tr><td colspan=4>Nenhum insumo cadastrado.</td></tr>'}</tbody>"
            f"</table></div>{formulario}"
            if disponivel
            else '<p role="alert" class="erro">API de estoque indisponível. '
            "Verifique se ela está rodando no modo maquete e atualize a página.</p>"
        )
        + "</div></section>"
    )
    nomes = {t.codigo: t.nome for t, _ in historico}
    cards = []
    for talhao, opcoes_safra in safra:
        itens_safra = "".join(
            f"<li><b>{texto(a.candidato.cultura)}</b>: {texto(a.estado)}. "
            + "; ".join(texto(m) for m in a.motivos)
            + "</li>"
            for a in opcoes_safra
        )
        cards.append(
            f'<article class="card"><h3>{texto(nomes.get(talhao.codigo, talhao.codigo))}</h3>'
            f"<p>{numero(talhao.area_ha)} ha • Atual: {texto(talhao.cultura_atual)}</p>"
            + (
                f"<ul>{itens_safra}</ul>"
                if itens_safra
                else "<p>Sem opções cadastradas.</p>"
            )
            + "</article>"
        )
    safras = (
        '<section id="safra"><h2>O que avaliar para o próximo ciclo</h2>'
        "<p>Triagem por janela, disponibilidade de água, rotação e revisão do solo. "
        "Valide as opções com um responsável técnico antes de decidir.</p>"
        f'<div class="grid">{"".join(cards)}</div></section>'
    )
    if colheita:
        talhao, dados = colheita
        col = (
            f"<p><b>{texto(dados['armazenado_kg'])} kg</b> armazenados no cenário "
            f"do talhão {texto(talhao)} • {texto(dados['viagens'])} viagens • "
            f"{texto(dados['espera_min'])} min de espera</p>"
        )
    else:
        col = "<p>O cenário de colheita aparece quando o app está no modo maquete.</p>"
    col = f'<section id="colheita" class="panel"><h2>Colheita de teste</h2>{col}</section>'
    solo = ""
    if amostras_solo is not None:
        opcoes = "".join(
            f'<option value="{codigo}"{" selected" if (talhao_solo or "") == codigo else ""}>'
            f"{rotulo}</option>"
            for codigo, rotulo in (("", "Todos"), ("A", "Talhão A"),
                                   ("B", "Talhão B"), ("C", "Talhão C"))
        )
        linhas_html = "".join(
            f"<tr><td>{texto(codigo)}</td><td>{ph}</td></tr>"
            for codigo, ph in linhas_solo
        )
        resultados = (
            "<table><thead><tr><th>Talhão</th><th>pH</th></tr></thead>"
            f"<tbody>{linhas_html}</tbody></table>"
            if linhas_solo else "<p>Nenhuma amostra simulada para esta seleção.</p>"
        )
        solo = (
            '<section id="solo" class="panel"><h2>pH do solo</h2>'
            "<p>Amostras simuladas</p>"
            '<form method="get" action="/#solo"><label>Filtrar por talhão'
            f'<select name="talhao_solo">{opcoes}</select></label>'
            '<button type="submit">Filtrar</button></form>'
            f"{resultados}</section>"
        )
    mensagem = f'<p role="alert" class="erro">{texto(erro)}</p>' if erro else ""
    links = (
        '<footer><a href="/bi/estoque.csv">CSV de estoque</a>'
        '<a href="/bi/safra.csv">CSV da próxima safra</a></footer>'
    )
    return pagina(
        "Visão geral",
        mensagem
        + resumo
        + secao_talhoes(historico, token, temporario=temporario)
        + estoque
        + solo
        + safras
        + col
        + links,
        modo,
        link_estoque="/estoque/atualizar" if via_api else "#estoque",
    )
