"""Montagem do post e envio ao canal do Telegram (parse_mode=HTML)."""

import time
from html import escape
import requests
import config

class TelegramError(RuntimeError):
    pass

def montar_mensagem(oferta: dict, link: str) -> str:
    """Texto público. Não mostra a comissão."""
    titulo = escape(oferta.get("productName") or "Oferta Shopee")
    if len(titulo) > 120:
        titulo = titulo[:117] + "..."

    preco = float(oferta["priceMin"]) if oferta.get("priceMin") else None
    preco_max = float(oferta["priceMax"]) if oferta.get("priceMax") else None
    desconto = oferta.get("priceDiscountRate") or 0

    linhas = [f"🔥 <b>{titulo}</b>", ""]
    if preco is not None:
        prefixo = "a partir de " if preco_max and preco_max > preco else ""
        extra = f" ({desconto}% OFF)" if desconto else ""
        linhas.append(f"💰 {prefixo}<b>{_reais(preco)}</b>{extra}")
    if oferta.get("ratingStar"):
        linhas.append(f"⭐ {float(oferta['ratingStar']):.1f}")
    if oferta.get("sales"):
        linhas.append(f"🛍 {int(oferta['sales']):,} vendidos".replace(",", "."))

    linhas += ["", f'🛒 <a href="{escape(link, quote=True)}">Ver na Shopee</a>',
               "", "<i>Preço e estoque podem mudar a qualquer momento.</i>"]
    return "\n".join(linhas)

def _reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _chamar(metodo: str, dados: dict) -> dict:
    url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/{metodo}"
    dados = {"chat_id": config.TELEGRAM_CHAT_ID, "parse_mode": "HTML", **dados}

    for tentativa in (1, 2):
        try:
            resposta = requests.post(url, data=dados, timeout=30)
        except requests.RequestException as erro:
            # a mensagem do requests traz a URL e o token :: não repassar
            raise TelegramError(f"falha de rede ({type(erro).__name__})") from None
        try:
            corpo = resposta.json()
        except ValueError:
            raise TelegramError(f"resposta inválida (HTTP {resposta.status_code})") from None

        if corpo.get("ok"):
            return corpo["result"]

        espera = (corpo.get("parameters") or {}).get("retry_after")
        if resposta.status_code == 429 and espera and tentativa == 1:
            time.sleep(min(int(espera), 60))
            continue
        raise TelegramError(f"{resposta.status_code}: {corpo.get('description')}")

def enviar(texto: str, imagem_url: str | None = None) -> int:
    """Envia com foto; se o Telegram recusar a imagem, envia só o texto. Devolve o message_id."""
    if imagem_url:
        try:
            return _chamar("sendPhoto", {"photo": imagem_url, "caption": texto})["message_id"]
        except TelegramError:
            pass
    return _chamar("sendMessage", {"text": texto})["message_id"]
