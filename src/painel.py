"""Desenho do painel no terminal"""

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

import config

COR_STATUS = {"ATIVO": "green", "PAUSADO": "yellow", "POSTANDO": "cyan"}
COR_POST = {"OK": "green", "FALHA": "red", "PENDENTE": "yellow"}

def formatar_tempo(segundos: float) -> str:
    minutos, seg = divmod(int(max(0, segundos)), 60)
    horas, minutos = divmod(minutos, 60)
    return f"{horas}:{minutos:02d}:{seg:02d}" if horas else f"{minutos:02d}:{seg:02d}"

def _topo(estado: dict) -> Panel:
    cor = COR_STATUS.get(estado["status"], "white")
    texto = Text()
    texto.append(f"● {estado['status']}", style=f"bold {cor}")
    if estado["status"] == "ATIVO":
        texto.append(f"   próxima postagem em {formatar_tempo(estado['proxima_em'])}")
    elif estado["status"] == "PAUSADO":
        texto.append("   (pausado, nada será postado)")
    texto.append(
        f"\n{config.OFERTAS_POR_POSTAGEM} oferta(s) a cada {config.INTERVALO_MINUTOS:g} min"
        f"  |  nota ≥ {config.NOTA_MINIMA}  |  desconto ≥ {config.DESCONTO_MINIMO}%",
        style="dim",
    )
    if estado.get("mensagem"):
        texto.append(f"\n{estado['mensagem']}", style="yellow")
    return Panel(texto, title="[bold cyan]SHOPEEBOT[/bold cyan]", border_style="cyan")

def _metricas_bot(resumo: dict) -> Panel:
    tabela = Table.grid(padding=(0, 3))
    for titulo in ("Hoje", "Semana", "Total", "Falhas hoje"):
        tabela.add_column(justify="center")
    cor_falhas = "red" if resumo["falhas_hoje"] else "green"
    tabela.add_row("Hoje", "Semana", "Total", "Falhas hoje", style="dim")
    tabela.add_row(
        Text(str(resumo["hoje"]), style="bold cyan"),
        Text(str(resumo["semana"]), style="bold cyan"),
        Text(str(resumo["total"]), style="bold cyan"),
        Text(str(resumo["falhas_hoje"]), style=f"bold {cor_falhas}"),
    )
    return Panel(tabela, title="Postagens do bot", border_style="bright_black")

def _reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _afiliado(estado: dict) -> Panel:
    titulo = "Resultado de afiliado (7 dias)"
    dados = estado.get("afiliado")

    if estado.get("afiliado_erro"):
        return Panel(Text(f"Não consegui atualizar: {estado['afiliado_erro']}", style="red"),
                     title=titulo, border_style="red")
    if dados is None:
        return Panel(Text("Carregando...", style="dim"), title=titulo, border_style="bright_black")

    tabela = Table.grid(padding=(0, 3))
    for _ in range(3):
        tabela.add_column(justify="center")
    tabela.add_row("Pedidos", "Comissão", "Por status", style="dim")
    status = " · ".join(f"{k} {v}" for k, v in dados["por_status"].items()) or "—"
    tabela.add_row(
        Text(str(dados["pedidos"]), style="bold cyan"),
        Text(_reais(dados["comissao"]), style="bold green"),
        Text(status),
    )
    return Panel(tabela, title=titulo, subtitle=f"atualizado às {dados.get('atualizado', '')}",
                 border_style="bright_black")

def _desempenho(estado: dict) -> Panel:
    dados = estado.get("afiliado")
    ranking = dados["ranking"][:5] if dados else []

    tabela = Table(box=box.SIMPLE_HEAD, expand=True, header_style="bold cyan")
    tabela.add_column("Pedidos", justify="right", width=7)
    tabela.add_column("Comissão", justify="right", width=12)
    tabela.add_column("Oferta", ratio=1, no_wrap=True, overflow="ellipsis")
    for r in ranking:
        tabela.add_row(str(r["pedidos"]), _reais(r["comissao"]), Text(r["titulo"]))
    if not ranking:
        tabela.add_row("", "", Text("Nenhuma conversão nos últimos 7 dias.", style="dim"))
    return Panel(tabela, title="Desempenho por oferta", border_style="bright_black")

def _ultimos(posts: list[dict]) -> Panel:
    tabela = Table(box=box.SIMPLE_HEAD, expand=True, header_style="bold cyan")
    tabela.add_column("Hora", width=5)
    tabela.add_column("Status", width=8)
    tabela.add_column("Com.", justify="right", width=6)
    tabela.add_column("Produto", ratio=1, no_wrap=True, overflow="ellipsis")

    for p in posts:
        # Text(...) em vez de string: colchetes no título não viram marcação do rich
        tabela.add_row(
            (p["criado_em"] or "")[11:16],
            Text(p["status"], style=COR_POST.get(p["status"], "white")),
            f"{(p['comissao'] or 0) * 100:.1f}%",
            Text(p["titulo"] or "—"),
        )
    if not posts:
        tabela.add_row("", "", "", Text("Nenhuma postagem ainda.", style="dim"))
    return Panel(tabela, title="Últimas postagens", border_style="bright_black")

def montar(estado: dict) -> Group:
    return Group(
        _topo(estado),
        _metricas_bot(estado["resumo"]),
        _afiliado(estado),
        _desempenho(estado),
        _ultimos(estado["ultimos"]),
        Text(" [n] postar agora   [p] pausar/retomar   [q] sair", style="dim"),
    )
