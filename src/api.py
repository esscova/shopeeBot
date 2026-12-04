
"""
Cliente de comunicação com a API GraphQL da Shopee.
"""

import json
import requests

from src.config import APP_ID, SECRET, ENDPOINT
from src.auth import gerar_authorization_header


def executar_query(query: str, variables: dict | None = None) -> dict:

    body = {"query": query}

    if variables:
        body["variables"] = variables

    payload = json.dumps(body, separators=(",", ":"))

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
