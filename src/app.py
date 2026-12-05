"""ShopeeBot: painel no terminal que posta ofertas enquanto estiver aberto.

    uv run python app.py             # abre o painel
    uv run python app.py --uma-vez   # faz uma postagem e sai (teste)
"""

import argparse
import random
import sys
import time

from rich.console import Console
from rich.live import Live

import config
import historico
import painel
import shopee
import telegram

console = Console()

def escolher_ofertas(quantidade: int) -> list[dict]:
    """Busca na API e devolve as primeiras ofertas que passam nos filtros e não repetem."""

    ja_postados = historico.bloqueados(config.DIAS_SEM_REPETIR)
    excluidas = [p.lower() for p in config.PALAVRAS_EXCLUIDAS]
    escolhidas, vistos, ultimo_erro = [], set(), None

    termos = list(config.PALAVRAS_CHAVE) or [None]   # None = sem tema
    random.shuffle(termos)# varia o assunto entre postagens

    for termo in termos:
        for pagina in range(1, config.PAGINAS_BUSCA + 1):
            try:
                ofertas = shopee.buscar_ofertas(pagina=pagina, palavra_chave=termo)
            except Exception as erro:# uma palavra falhando não derruba as outras
                ultimo_erro = erro
                break

            for oferta in ofertas:
                item_id = str(oferta["itemId"])
                titulo = (oferta.get("productName") or "").lower()
                nota = float(oferta.get("ratingStar") or 0)
                desconto = oferta.get("priceDiscountRate") or 0

                if item_id in ja_postados or item_id in vistos:
                    continue
                if nota < config.NOTA_MINIMA or desconto < config.DESCONTO_MINIMO:
                    continue
                if any(palavra in titulo for palavra in excluidas):
                    continue
                if not oferta.get("productLink"):
                    continue

                vistos.add(item_id)
                escolhidas.append(oferta)
                if len(escolhidas) >= quantidade:
                    return escolhidas

    if not escolhidas and ultimo_erro:
        raise ultimo_erro
    return escolhidas

def postar(oferta: dict) -> str | None:
    """Posta uma oferta e registra. Devolve None se deu certo, ou o texto do erro."""
    
    post_id = historico.criar_post(oferta)
    
    try:
        link = shopee.gerar_link(oferta["productLink"], ["bot", f"p{post_id}"])
        texto = telegram.montar_mensagem(oferta, link)
        message_id = telegram.enviar(texto, oferta.get("imageUrl"))
        historico.marcar_ok(post_id, link, message_id)
        return None
    except Exception as erro:
        historico.marcar_falha(post_id, str(erro))
        return str(erro)

def rodada() -> str:
    """Uma postagem completa. Devolve uma frase com o resultado (não imprime nada)."""

    try:
        ofertas = escolher_ofertas(config.OFERTAS_POR_POSTAGEM)
    except Exception as erro:
        return f"Erro ao buscar ofertas: {erro}"

    if not ofertas:
        return "Nenhuma oferta passou nos filtros (ou todas já foram postadas)."

    erros = [e for e in (postar(o) for o in ofertas) if e]
    ok = len(ofertas) - len(erros)
    if erros:
        return f"{ok} postada(s), {len(erros)} falha(s): {erros[0]}"
    return f"{ok} oferta(s) postada(s) às {time.strftime('%H:%M')}."

#painel
def ler_tecla() -> str | None:
    """Tecla apertada, sem bloquear (Windows). Em outros sistemas, só Ctrl+C sai."""
    try:
        import msvcrt
    except ImportError:
        return None
    return msvcrt.getwch().lower() if msvcrt.kbhit() else None

def atualizar_dados(estado: dict) -> None:
    estado["resumo"] = historico.resumo()
    estado["ultimos"] = historico.ultimos(8)

def atualizar_afiliado(estado: dict) -> None:
    try:
        conversoes = shopee.buscar_conversoes(7)
        estado["afiliado"] = historico.resumir_conversoes(conversoes)
        estado["afiliado"]["atualizado"] = time.strftime("%H:%M")
        estado["afiliado_erro"] = ""
    except Exception as erro:
        estado["afiliado_erro"] = str(erro)

def executar_painel(tecla=ler_tecla, dormir=time.sleep) -> None:
    intervalo = config.INTERVALO_MINUTOS * 60
    estado = {"status": "ATIVO", "proxima_em": intervalo, "mensagem": ""}
    atualizar_dados(estado)

    proxima = time.monotonic() + intervalo
    pausado = False
    ultima_atualizacao = time.monotonic()
    proximo_afiliado = 0.0  # 0 = busca já na primeira volta; depois a cada 10 min

    with Live(painel.montar(estado), console=console, screen=True, auto_refresh=False) as live:
        while True:
            apertou = tecla()
            if apertou == "q":
                break
            if apertou == "p":
                pausado = not pausado
                if not pausado:
                    proxima = time.monotonic() + intervalo

            agora = time.monotonic()
            hora_de_postar = apertou == "n" or (not pausado and agora >= proxima)

            if hora_de_postar:
                estado["status"] = "POSTANDO"
                estado["mensagem"] = "Buscando e postando..."
                live.update(painel.montar(estado), refresh=True)

                estado["mensagem"] = rodada()
                proxima = time.monotonic() + intervalo
                atualizar_dados(estado)
                ultima_atualizacao = time.monotonic()
                agora = time.monotonic()

            if agora >= proximo_afiliado:
                atualizar_afiliado(estado)
                proximo_afiliado = time.monotonic() + 600
                agora = time.monotonic()

            if agora - ultima_atualizacao > 30:  #pega de fora tb
                atualizar_dados(estado)
                ultima_atualizacao = agora

            estado["status"] = "PAUSADO" if pausado else "ATIVO"
            estado["proxima_em"] = proxima - agora
            live.update(painel.montar(estado), refresh=True)
            dormir(0.2)

#main
def main() -> int:
    if faltando := config.validar():
        print(f"Faltam no .env: {', '.join(faltando)}")
        return 1

    historico.iniciar()
    parser = argparse.ArgumentParser()
    parser.add_argument("--uma-vez", action="store_true", help="faz uma postagem e sai")
    args = parser.parse_args()

    if args.uma_vez:
        print(rodada())
        return 0

    try:
        executar_painel()
    except KeyboardInterrupt:
        pass
    print("ShopeeBot encerrado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
