
"""
Ponto de entrada do ShopeeBot.
"""

from rich.console import Console
from src.products import buscar_produtos
from src.display import exibir_produtos

console = Console()

def main() -> None:

    keyword = ""

    try:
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

    except Exception as erro:

        console.print(
            f"[bold red]Erro ao executar ShopeeBot:[/bold red] {erro}"
        )


if __name__ == "__main__":
    main()
