
# DEPENDENCIAS #
import os
import time
import hashlib
import json
import requests
from dotenv import load_dotenv

# CONFIGURAÇÕES #
load_dotenv()

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"
APP_ID = os.environ.get("SHOPEE_APP_ID")
SECRET = os.environ.get("SHOPEE_SECRET")


if not APP_ID or not SECRET:
    raise RuntimeError("Credenciais não encontradas no .env")

# AUTENTICAÇÃO #
def gerar_authorization_header(app_id: str, secret: str, payload: str) -> str:
    timestamp = int(time.time())
    base = f"{app_id}{timestamp}{payload}{secret}"
    signature = hashlib.sha256(base.encode("utf-8")).hexdigest()

    return (
        f"SHA256 Credential={app_id}, "
        f"Timestamp={timestamp}, "
        f"Signature={signature}"
    )

# CLIENTE GRAPHQL #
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
            payload,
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
            erro.get("message", "Erro GraphQL desconhecido")
            for erro in erros
        ]

        raise RuntimeError(
            "Erro GraphQL: " + "; ".join(mensagens)
        )

    if "data" not in resultado:
        raise RuntimeError("Resposta da API não contém dados.")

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

    print("Conexão estabelecida com sucesso!")
    print(data)



def buscar_produtos(
    keyword: str,
    limit: int = 5,
    sort_type: int = 2,
    page: int = 1,
) -> list[dict]:

    query = """
    query BuscarProdutos(
        $keyword: String,
        $sortType: Int,
        $page: Int,
        $limit: Int
    ) {
        productOfferV2(
            keyword: $keyword,
            sortType: $sortType,
            page: $page,
            limit: $limit
        ) {
            nodes {
                itemId
                productName
                offerLink
                commissionRate
            }
            pageInfo {
                page
                limit
                hasNextPage
            }
        }
    }
    """

    variables = {
        "keyword": keyword,
        "sortType": sort_type,
        "page": page,
        "limit": limit,
    }

    data = executar_query(query, variables)

    return data["productOfferV2"]["nodes"]


# APRESENTAÇÃO #
def exibir_produtos(produtos: list[dict]) -> None:

    if not produtos:
        print("Nenhum produto encontrado.")
        return

    for indice, produto in enumerate(produtos, start=1):

        print(f"\n{'=' * 60}")
        print(f"PRODUTO {indice}")
        print(f"{'=' * 60}")

        print(f"ID:         {produto.get('itemId', 'Não informado')}")
        print(f"Nome:       {produto.get('productName', 'Não informado')}")
        print(f"Comissão:   {produto.get('commissionRate', 'Não informado')}")
        print(f"Link:       {produto.get('offerLink', 'Não informado')}")

# MAIN #
def main() -> None:
    try:
        testar_conexao()

        produtos = buscar_produtos(
            keyword="notebook",
            limit=5,
            sort_type=2,
        )

        exibir_produtos(produtos)

    except requests.exceptions.RequestException as erro:
        print(f"Erro na comunicação HTTP: {erro}")

    except (RuntimeError, KeyError) as erro:
        print(f"Erro na aplicação: {erro}")

if __name__ == "__main__":
    main()