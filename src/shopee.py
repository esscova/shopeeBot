"""Tudo que fala com a API de afiliados da Shopee: assinatura, retry, ofertas e link curto."""

import hashlib
import json
import time
import requests
import config

CODIGOS_TRANSITORIOS = {10000, 10030} # 10000 = "System Error" | 10030 = limite de requisições


class ShopeeError(RuntimeError):
    def __init__(self, codigo, mensagem):
        self.codigo = codigo
        super().__init__(f"[{codigo}] {mensagem}")

def _assinar(payload: str) -> str:
    timestamp = int(time.time())
    base = f"{config.APP_ID}{timestamp}{payload}{config.SECRET}"
    assinatura = hashlib.sha256(base.encode("utf-8")).hexdigest()
    return (
        f"SHA256 Credential={config.APP_ID}, "
        f"Timestamp={timestamp}, Signature={assinatura}"
    )

def consultar(query: str, variaveis: dict | None = None, tentativas: int = 4) -> dict:
    """Executa uma query/mutation GraphQL, repetindo em erros passageiros."""
    corpo = {"query": query}
    if variaveis:
        corpo["variables"] = variaveis
    payload = json.dumps(corpo, separators=(",", ":"))  # montado uma vez só

    for tentativa in range(1, tentativas + 1):
        headers = {"Content-Type": "application/json", "Authorization": _assinar(payload)}
        try:
            resposta = requests.post(config.ENDPOINT, data=payload, headers=headers, timeout=30)
            resposta.raise_for_status()
        except (requests.ConnectionError, requests.Timeout) as erro:
            if tentativa < tentativas:
                time.sleep(2 ** (tentativa - 1))
                continue
            raise ShopeeError("rede", str(erro)) from erro

        resultado = resposta.json()
        if resultado.get("errors"):
            erro = resultado["errors"][0]
            codigo = erro.get("extensions", {}).get("code")
            if codigo in CODIGOS_TRANSITORIOS and tentativa < tentativas:
                time.sleep(2 ** (tentativa - 1))  # 1s, 2s, 4s
                continue
            raise ShopeeError(codigo, erro.get("message", "erro desconhecido"))

        return resultado["data"]

CAMPOS_OFERTA = """
    itemId productName shopName imageUrl productLink offerLink
    priceMin priceMax priceDiscountRate ratingStar sales
    commissionRate commission
"""

_cache: dict[tuple, tuple[float, list[dict]]] = {}
CACHE_SEGUNDOS = 600  # repete a mesma busca no máximo a cada 10 min (poupa a API)


def buscar_ofertas(pagina: int = 1, limite: int = 50, ordenar_por: int | None = None,
                   palavra_chave: str | None = None) -> list[dict]:
    """Uma página de ofertas de produto (productOfferV2)."""
    if ordenar_por is None:
        ordenar_por = config.ORDENAR_POR_PALAVRA if palavra_chave else config.ORDENAR_POR

    chave = (pagina, limite, ordenar_por, palavra_chave)
    guardado = _cache.get(chave)
    if guardado and time.monotonic() - guardado[0] < CACHE_SEGUNDOS:
        return guardado[1]

    argumentos = f"limit: {int(limite)}, page: {int(pagina)}, sortType: {int(ordenar_por)}"
    if palavra_chave:
        argumentos += f", keyword: {json.dumps(palavra_chave, ensure_ascii=False)}"

    dados = consultar(f"{{ productOfferV2({argumentos}) {{ nodes {{ {CAMPOS_OFERTA} }} }} }}")
    ofertas = dados["productOfferV2"]["nodes"]
    _cache[chave] = (time.monotonic(), ofertas)
    return ofertas

def gerar_link(url_produto: str, sub_ids: list[str]) -> str:
    """Link curto de afiliado. Os sub_ids (até 5) voltam no relatório de conversões."""
    dados = consultar(
        """mutation($url: String!, $subIds: [String!]) {
             generateShortLink(input: { originUrl: $url, subIds: $subIds }) { shortLink }
           }""",
        {"url": url_produto, "subIds": sub_ids},
    )
    link = (dados.get("generateShortLink") or {}).get("shortLink")
    if not link:
        raise ShopeeError("sem_link", "a API não devolveu o link curto")
    return link

CAMPOS_CONVERSAO = """
    purchaseTime conversionId totalCommission netCommission utmContent
    orders { orderId orderStatus items { itemId itemName qty actualAmount itemTotalCommission } }
"""

def buscar_conversoes(dias: int = 7) -> list[dict]:
    """Conversões (vendas atribuídas aos seus links) dos últimos N dias."""
    fim = int(time.time())
    inicio = fim - dias * 86400
    nodes, scroll_id = [], None

    for _ in range(10):  # trava de segurança: no máximo 10 páginas
        argumentos = (
            f"purchaseTimeStart: {inicio}, purchaseTimeEnd: {fim}, "
            "conversionStatus: ALL, categoryType: ALL, orderStatus: ALL, "
            "buyerType: ALL, productType: ALL, fraudStatus: ALL, device: ALL"
        )
        if scroll_id:
            argumentos += f", scrollId: {json.dumps(scroll_id)}"

        dados = consultar(
            f"{{ conversionReport({argumentos}) {{ nodes {{ {CAMPOS_CONVERSAO} }} "
            "pageInfo { hasNextPage scrollId } } }"
        )
        relatorio = dados["conversionReport"]
        nodes += relatorio.get("nodes") or []

        info = relatorio.get("pageInfo") or {}
        if not info.get("hasNextPage") or not info.get("scrollId"):
            break
        scroll_id = info["scrollId"]

    return nodes

if __name__ == "__main__":
    # teste rápido:  uv run python shopee.py
    if faltando := [n for n in config.validar() if n.startswith("SHOPEE")]:
        raise SystemExit(f"Faltam no .env: {', '.join(faltando)}")
    for oferta in buscar_ofertas(limite=3):
        print(f"{float(oferta['commissionRate']) * 100:.1f}%  {oferta['productName'][:60]}")
