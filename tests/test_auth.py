
"""
Testes do módulo de autenticação.
"""

from src.auth import gerar_authorization_header

def test_gerar_authorization_header():

    header = gerar_authorization_header(
        app_id="12345",
        secret="segredo_teste",
        payload="payload_teste",
    )

    assert header.startswith("SHA256 Credential=12345,")
    assert "Timestamp=" in header
    assert "Signature=" in header

    print("Teste de autenticação executado com sucesso!")


if __name__ == "__main__":
    test_gerar_authorization_header()