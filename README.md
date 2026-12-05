# ShopeeBot

Bot em Python que busca ofertas na **API de Afiliados da Shopee**, gera o seu link de afiliado e publica as ofertas em um **canal do Telegram**. Ele roda em um painel no terminal (feito com [`rich`](https://github.com/Textualize/rich)) que mostra o status, as últimas postagens e as métricas enquanto estiver aberto.

![Painel do ShopeeBot](assets/painel.png)

## O que ele faz

- Busca ofertas de produto na Shopee (`productOfferV2`), por maior comissão, mais vendidos ou por **palavras-chave** do tema do canal.
- Filtra por nota mínima e desconto mínimo, ignora títulos com palavras indesejadas e **não repete** um produto por N dias.
- Gera um link curto de afiliado (`generateShortLink`) com um `subId` por postagem, para saber qual oferta rendeu.
- Publica no Telegram com foto (e, se a foto for recusada, só com texto). A comissão **não** aparece no post público.
- Mostra no painel: postagens de hoje/semana/total, falhas, pedidos e comissão dos últimos 7 dias e o ranking das ofertas que mais renderam.

## Requisitos

- Python 3.10 ou superior e o [uv](https://docs.astral.sh/uv/)
- Conta no Programa de Afiliados da Shopee com acesso à **Open API** (AppId e Secret)
- Um bot do Telegram e um canal onde ele seja administrador

## Instalação

```powershell
git clone https://github.com/esscova/shopeeBot.git
cd shopeeBot
uv sync
```

Copie o `.env.example` para `.env` e preencha:

```
SHOPEE_APP_ID=
SHOPEE_SECRET=
TELEGRAM_TOKEN=
TELEGRAM_CHAT_ID=
```

| Variável | Onde conseguir |
|---|---|
| `SHOPEE_APP_ID` e `SHOPEE_SECRET` | Portal de afiliados da Shopee, na área da Open API |
| `TELEGRAM_TOKEN` | Converse com o [@BotFather](https://t.me/BotFather) e use `/newbot` |
| `TELEGRAM_CHAT_ID` | `@nome_do_canal` (canal público) ou o número `-100...` (canal privado) |

No Telegram, adicione o bot como **administrador** do canal, com permissão de publicar mensagens.

> O arquivo `.env` guarda segredos e não deve ser enviado ao Git (já está no `.gitignore`). Se o token vazar, gere outro com `/revoke` no BotFather.

## Como usar

```powershell
uv run python src/app.py             # abre o painel e posta de tempos em tempos
uv run python src/app.py --uma-vez   # faz uma postagem e sai (bom para testar)
```

No painel:

| Tecla | Ação |
|---|---|
| `n` | postar agora |
| `p` | pausar / retomar (ao retomar, a contagem recomeça) |
| `q` | sair (`Ctrl+C` também) |

O bot **só posta enquanto o painel estiver aberto**. A primeira postagem acontece depois de um intervalo completo; use `n` para postar na hora. As teclas só funcionam no Windows.

## Configuração

Os ajustes ficam no `src/config.py`:

| Opção | O que faz |
|---|---|
| `OFERTAS_POR_POSTAGEM` | quantas ofertas a cada postagem |
| `INTERVALO_MINUTOS` | de quanto em quanto tempo o bot posta |
| `ORDENAR_POR` | sem palavras-chave: `5` maior comissão, `2` mais vendidos |
| `ORDENAR_POR_PALAVRA` | com palavras-chave: `1` mais relevante (recomendado) |
| `PAGINAS_BUSCA` | quantas páginas de 50 ofertas olhar em cada busca |
| `NOTA_MINIMA` | nota mínima do produto (ex.: `4.5`) |
| `DESCONTO_MINIMO` | desconto mínimo em % |
| `DIAS_SEM_REPETIR` | por quantos dias um produto não volta a ser postado |
| `PALAVRAS_CHAVE` | tema do canal; lista vazia = ofertas de tudo |
| `PALAVRAS_EXCLUIDAS` | ofertas com estas palavras no título são ignoradas |

Exemplos de tema:

```python
PALAVRAS_CHAVE = ["maquiagem", "batom", "base facial", "skincare"]       # beleza
PALAVRAS_CHAVE = ["fone bluetooth", "smartwatch", "carregador", "mouse"]  # tecnologia
```

A cada postagem o bot sorteia a ordem das palavras, para variar o assunto. Para **dois canais** com temas diferentes, use duas cópias do projeto, cada uma com o seu `.env` e o seu `config.py`.

## Como funciona

1. **Busca.** Pede à API páginas de ofertas (com cache de 10 minutos para poupar chamadas).
2. **Escolha.** Aplica os filtros e pula o que já foi postado ou falhou nas últimas 24 horas.
3. **Registro.** Grava a tentativa no SQLite antes de enviar; o número dela vira o `subId` do link.
4. **Envio.** Gera o link curto, monta o texto em HTML e publica no canal.
5. **Métricas.** A cada 10 minutos consulta o relatório de conversões (`conversionReport`) e liga cada venda à oferta pelo `subId`.

Erros passageiros da API (códigos `10000` e `10030`) são repetidos automaticamente, com espera crescente. Falhas aparecem no painel e não o derrubam.

## Estrutura

```
src/
  app.py        painel, laço de postagem e escolha das ofertas
  painel.py     visual do terminal
  shopee.py     API da Shopee: assinatura, retry, ofertas, link curto e conversões
  telegram.py   montagem do post e envio ao canal
  historico.py  histórico no SQLite e cálculo das métricas
  config.py     ajustes e leitura do .env
data/           banco historico.db (criado sozinho, fora do Git)
```

## Problemas comuns

| Sintoma | O que verificar |
|---|---|
| `Faltam no .env: ...` | preencha as variáveis listadas no `.env` |
| `[10020] ...` | AppId ou Secret incorretos, ou aplicativo desativado |
| `[10030] ...` | limite de requisições; aumente o intervalo |
| `chat not found` ou `bot is not a member` | confira o `TELEGRAM_CHAT_ID` e se o bot é administrador do canal |
| "Nenhuma oferta passou nos filtros" | afrouxe nota/desconto, aumente `PAGINAS_BUSCA` ou acrescente palavras-chave |
| Painel mostra erro em "Resultado de afiliado" | a mensagem traz o código da API; vendas só aparecem depois de confirmadas |

## Avisos

- Os preços e o estoque mudam; o post já avisa disso. Confira as regras do Programa de Afiliados da Shopee e as do Telegram, e deixe claro ao seu público que os links são de afiliado.
- O formato exato do `utmContent` e dos status dos pedidos no relatório de conversões foi tratado de forma tolerante; ajuste se a sua conta devolver algo diferente.