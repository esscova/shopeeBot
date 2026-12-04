
"""
Apresentação de produtos e ofertas no terminal.
"""

from decimal import Decimal

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich import box

console = Console()

def formatar_preco(valor) -> str:

    if valor is None:
        return "Não informado"

    preco = f"{Decimal(str(valor)):,.2f}"

    preco = (
        preco.replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return f"R$ {preco}"


def exibir_produtos(
    produtos: list[dict],
    keyword: str,
    page_info: dict,
) -> None:

    if not produtos:

        console.print(
            Panel(
                "[yellow]Nenhum produto encontrado.[/yellow]",
                title="SHOPEEBOT",
                border_style="yellow",
            )
        )

        return

    tabela = Table(
        title="OFERTAS ENCONTRADAS",
        box=box.ROUNDED,
        header_style="bold cyan",
        border_style="bright_black",
        show_lines=True,
        expand=True,
    )

    tabela.add_column(
        "#",
        justify="center",
        style="dim",
        width=4
    )

    tabela.add_column(
        "Produto",
        min_width=25,
        ratio=4
    )

    tabela.add_column(
        "Preço",
        justify="right"
    )

    tabela.add_column(
        "Comissão",
        justify="right"
    )

    tabela.add_column(
        "Vendas",
        justify="right"
    )

    tabela.add_column(
        "Avaliação",
        justify="center"
    )

    tabela.add_column(
        "Link",
        justify="center"
    )

    for indice, produto in enumerate(
        produtos,
        start=1
    ):

        nome = produto.get(
            "productName",
            "Não informado"
        )

        preco_min = produto.get("priceMin")
        preco_max = produto.get("priceMax")

        if preco_min is not None and preco_max is not None:

            if Decimal(str(preco_min)) == Decimal(str(preco_max)):

                preco = formatar_preco(preco_min)

            else:

                preco = (
                    f"{formatar_preco(preco_min)} a "
                    f"{formatar_preco(preco_max)}"
                )

        else:

            preco = "Não informado"

        comissao = (
            float(produto.get("commissionRate") or 0) * 100
        )

        vendas = produto.get("sales", 0)

        avaliacao = produto.get("ratingStar")

        link = produto.get("offerLink")

        link_formatado = (
            f"[link={link}]Abrir[/link]"
            if link
            else "[dim]Indisponível[/dim]"
        )

        tabela.add_row(
            str(indice),
            nome,
            preco,
            f"[green]{comissao:.2f}%[/green]",
            str(vendas),
            (
                f"{float(avaliacao):.1f}"
                if avaliacao is not None
                else "N/D"
            ),
            link_formatado,
        )

    maior_comissao = max(
        float(p.get("commissionRate") or 0) * 100
        for p in produtos
    )

    resumo = Columns(
        [
            Panel(
                f"[bold cyan]{len(produtos)}[/bold cyan]",
                title="Produtos",
                border_style="bright_black",
            ),

            Panel(
                f"[bold green]{maior_comissao:.2f}%[/bold green]",
                title="Maior comissão",
                border_style="bright_black",
            ),

            Panel(
                f"[bold cyan]{page_info.get('page', 1)}[/bold cyan]",
                title="Página atual",
                border_style="bright_black",
            ),

            Panel(
                (
                    "[green]Sim[/green]"
                    if page_info.get("hasNextPage")
                    else "[yellow]Não[/yellow]"
                ),
                title="Próxima página",
                border_style="bright_black",
            ),
        ],
        equal=True,
    )

    console.print(
        f"[dim]Pesquisa:[/dim] "
        f"[bold cyan]{keyword}[/bold cyan]"
    )

    cabecalho = Panel(
        Text(
            "SHOPEEBOT",
            justify="center",
            style="bold white"
        ),
        subtitle="Monitor de ofertas Shopee",
        border_style="cyan",
    )

    console.print()
    console.print(cabecalho)
    console.print(resumo)
    console.print(tabela)
    console.print()
