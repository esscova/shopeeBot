
"""
Testes das operações de produtos.
"""

from unittest.mock import patch
from src.products import buscar_produtos

@patch("src.products.executar_query")
def test_buscar_produtos(mock_query):

    mock_query.return_value = {
        "productOfferV2": {
            "nodes": [],
            "pageInfo": {
                "page": 1,
                "limit": 5,
                "hasNextPage": False,
            },
        }
    }

    resultado = buscar_produtos(
        keyword="notebook",
        limit=5,
        sort_type=2,
        page=1,
    )

    assert resultado["nodes"] == []
    assert resultado["pageInfo"]["page"] == 1

    query_enviada = mock_query.call_args[0][0]

    assert 'keyword: "notebook"' in query_enviada
    assert "sortType: 2" in query_enviada

    print("Teste de produtos executado com sucesso!")


if __name__ == "__main__":
    test_buscar_produtos()
