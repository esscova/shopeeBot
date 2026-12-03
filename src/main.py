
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
APP_ID = os.environ.get('SHOPEE_APP_ID')
SECRET = os.environ.get('SHOPEE_SECRET')

if not APP_ID or not SECRET:
    raise RuntimeError('credenciais não encontradas no .env')

# AUXILIARES #
def gerar_authorization_header(app_id: str, secret: str, payload: str) -> str:
    timestamp = int(time.time())
    base = f"{app_id}{timestamp}{payload}{secret}"
    signature = hashlib.sha256(base.encode("utf-8")).hexdigest()
    return f"SHA256 Credential={app_id}, Timestamp={timestamp}, Signature={signature}"


def testar_conexao(app_id: str, secret: str) -> None:
    query = "{ shopeeOfferV2(limit: 1) { nodes { offerName } } }"
    payload = json.dumps({"query": query}, separators=(",", ":"))

    headers = {
        "Content-Type": "application/json",
        "Authorization": gerar_authorization_header(app_id, secret, payload),
    }

    response = requests.post(ENDPOINT, data=payload, headers=headers, timeout=30)
    response.raise_for_status()
    resultado = response.json()

    if "errors" in resultado:
        erro = resultado["errors"][0]
        codigo = erro.get("extensions", {}).get("code")
        print(f"---Conexão falhou: [{codigo}] {erro.get('message')}")
        return

    print("Conexão OK — credenciais e assinatura válidas.")
    print(resultado["data"])

# MAIN #
def main() -> None:
    testar_conexao(APP_ID, SECRET)

if __name__ == '__main__':
    main()