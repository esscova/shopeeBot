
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

def executar_query(query: str, variables: dict | None = None) -> dict:
    body = {"query": query}
    if variables:
        body["variables"] = variables
    payload = json.dumps(body, separators=(",", ":"))

    headers = {
        "Content-Type": "application/json",
        "Authorization": gerar_authorization_header(APP_ID, SECRET, payload),
    }
    response = requests.post(ENDPOINT, data=payload, headers=headers, timeout=30)
    response.raise_for_status()
    resultado = response.json()

    if "errors" in resultado:
        erro = resultado["errors"][0]
        codigo = erro.get("extensions", {}).get("code")
        raise RuntimeError(f"[{codigo}] {erro.get('message')}")

    return resultado["data"]

def testar_conexao() -> None:
    data = executar_query("{ shopeeOfferV2(limit: 1) { nodes { offerName } } }")
    print("Conexão OK:", data)

# MAIN #
def main() -> None:
    testar_conexao()

if __name__ == '__main__':
    main()