
# DEPENDÊNCIAS #
import os
import time
import hashlib
import json
import requests

from dotenv import load_dotenv
from decimal import Decimal

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich import box


# CONFIGURAÇÕES #
load_dotenv()

console = Console()

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"

APP_ID = os.environ.get("SHOPEE_APP_ID")
SECRET = os.environ.get("SHOPEE_SECRET")

if not APP_ID or not SECRET:
    raise RuntimeError("Credenciais não encontradas no .env")


# AUTENTICAÇÃO #
def gerar_authorization_header(
    app_id: str,
    secret: str,
    payload: str
) -> str:

    timestamp = int(time.time())

    base = f"{app_id}{timestamp}{payload}{secret}"

    signature = hashlib.sha256(
        base.encode("utf-8")
    ).hexdigest()

    return (
        f"SHA256 Credential={app_id}, "
        f"Timestamp={timestamp}, "
        f"Signature={signature}"
    )


# CLIENTE GRAPHQL #
def executar_query(
    query: str,
    variables: dict | None = None
) -> dict:

    body = {"query": query}

    if variables:
        body["variables"] = variables

    payload = json.dumps(
        body,
        separators=(",", ":")
    )

    headers = {
        "Content-Type": "application/json",
        "Authorization": gerar_authorization_header(
            APP_ID,
            SECRET,
            payload
        ),
    }

    response = requests.post(
        ENDPOINT,
        data=payload,
        headers=headers,
        timeout=30,
    )

    response.raise_for_status()

    resultado = response.json()

    if resultado.get("errors"):
        erros = resultado["errors"]

        mensagens = [
            erro.get(
                "message",
                "Erro GraphQL desconhecido"
            )
            for erro in erros
        ]

        raise RuntimeError(
            "Erro GraphQL: " + "; ".join(mensagens)
        )

    if "data" not in resultado:
        raise RuntimeError(
            "Resposta da API não contém dados."
        )

    return resultado["data"]


# OPERAÇÕES #
def testar_conexao() -> None:

    query = """
    {
        shopeeOfferV2(limit: 1) {
            nodes {
                offerName
            }
        }
    }
    """

    data = executar_query(query)

    console.print(
        "[green]Conexão estabelecida com sucesso![/green]"
    )

    console.print(data)


def buscar_produtos(
    keyword: str | None = None,
    limit: int = 5,
    sort_type: int = 2,
    page: int = 1,
) -> dict:

    args = [
        f"page: {page}",
        f"limit: {limit}",
        f"sortType: {sort_type}",
    ]

    if keyword is not None:
        keyword_segura = json.dumps(keyword, ensure_ascii=False)
        args.append(f"keyword: {keyword_segura}")

    args_str = ", ".join(args)

    query = f"""
    {{
        productOfferV2({args_str}) {{
            nodes {{
                itemId
                commissionRate
                sellerCommissionRate
                shopeeCommissionRate
                commission
                sales
                priceMin
                priceMax
                productCatIds
                ratingStar
                priceDiscountRate
                imageUrl
                productName
                shopId
                shopName
                shopType
                productLink
                offerLink
                periodStartTime
                periodEndTime
            }}
            pageInfo {{
                page
                limit
                hasNextPage
            }}
        }}
    }}
    """

    data = executar_query(query)

    return data["productOfferV2"]


# APRESENTAÇÃO #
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


# MAIN #
def main() -> None:
    keyword = ""
    resultado = buscar_produtos(
        keyword=keyword,
        limit=10,
        sort_type=1,
        page=1,
    )

    produtos = resultado["nodes"]

    page_info = resultado["pageInfo"]

    exibir_produtos(
        produtos,
        keyword=keyword,
        page_info=page_info,
    )


if __name__ == "__main__":
    main()
