
"""
Testes do cliente GraphQL.
"""

from unittest.mock import Mock, patch
from src.api import executar_query


@patch("src.api.requests.post")
def test_executar_query(mock_post):

    resposta = Mock()

    resposta.json.return_value = {
        "data": {
            "teste": {
                "resultado": "sucesso"
            }
        }
    }

    mock_post.return_value = resposta

    resultado = executar_query(
        query="{ teste { resultado } }"
    )

    assert resultado == {
        "teste": {
            "resultado": "sucesso"
        }
    }

    mock_post.assert_called_once()

    print("Teste do cliente GraphQL executado com sucesso!")


if __name__ == "__main__":
    test_executar_query()
