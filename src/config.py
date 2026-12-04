
"""
Configurações da aplicação.
"""

import os
from dotenv import load_dotenv

# CARREGAMENTO DAS VARIÁVEIS DE AMBIENTE #
load_dotenv()

APP_ID = os.environ.get("SHOPEE_APP_ID")
SECRET = os.environ.get("SHOPEE_SECRET")

if not APP_ID or not SECRET:
    raise RuntimeError("Credenciais não encontradas no .env")

# CONFIGURAÇÕES DA SHOPEE #
ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"