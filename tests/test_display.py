
"""
Testes do módulo de apresentação.
"""

from src.display import formatar_preco

def test_formatar_preco():

    assert formatar_preco(1234.56) == "R$ 1.234,56"
    assert formatar_preco(10) == "R$ 10,00"
    assert formatar_preco(None) == "Não informado"

    print("Teste de apresentação executado com sucesso!")


if __name__ == "__main__":
    test_formatar_preco()
