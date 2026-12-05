"""Configurações do ShopeeBot"""

import os
from dotenv import load_dotenv

load_dotenv()

#env
APP_ID = os.environ.get("SHOPEE_APP_ID")
SECRET = os.environ.get("SHOPEE_SECRET")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"

#bot
OFERTAS_POR_POSTAGEM = 1        # quantas ofertas a cada postagem
INTERVALO_MINUTOS = 3          # de quanto em quanto tempo posta
ORDENAR_POR = 5                 # 5 = maior comissão, 2 = mais vendidos
ORDENAR_POR_PALAVRA = 1         # quando há palavras-chave: 1 = mais relevante (recomendado)
PAGINAS_BUSCA = 3               # quantas páginas de 50 ofertas olhar
NOTA_MINIMA = 4.5
DESCONTO_MINIMO = 10            # % (priceDiscountRate)
DIAS_SEM_REPETIR = 30

# [] lista vazia para ofertas de tudo
# ["maquiagem", "batom", "base facial", "paleta de sombras", "skincare"]
# ["fone bluetooth", "smartwatch", "carregador", "teclado", "mouse gamer"]
PALAVRAS_CHAVE: list[str] = ["maquiagem", "batom", "base facial", "paleta de sombras", "skincare", "skincare coreano", "gloss", "Ruby Rose", "celimax"] #[]

# ofertas cujo título tenha alguma destas palavras são ignoradas
PALAVRAS_EXCLUIDAS: list[str] = ["capinha", "película", "adesivo"]

def validar() -> list[str]:
    """Devolve os nomes das variáveis do .env que estão faltando."""
    exigidas = {
        "SHOPEE_APP_ID": APP_ID,
        "SHOPEE_SECRET": SECRET,
        "TELEGRAM_TOKEN": TELEGRAM_TOKEN,
        "TELEGRAM_CHAT_ID": TELEGRAM_CHAT_ID,
    }
    return [nome for nome, valor in exigidas.items() if not valor]
