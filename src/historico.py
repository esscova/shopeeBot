"""Histórico do que o bot postou"""

import re
import sqlite3
from pathlib import Path

def _raiz() -> Path:
    """Raiz do projeto: a pasta do pyproject.toml (funciona com os arquivos na raiz ou em src/)."""
    pasta = Path(__file__).resolve().parent
    return pasta if (pasta / "pyproject.toml").exists() else pasta.parent

DB = _raiz() / "data" / "historico.db"

def _conectar() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def iniciar() -> None:
    with _conectar() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id     TEXT NOT NULL,
                titulo      TEXT,
                comissao    REAL,-- taxa 0.15 = 15%
                link        TEXT,
                message_id  INTEGER,
                status      TEXT NOT NULL, -- PENDENTE, OK ou FALHA
                erro        TEXT,
                criado_em   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
        """)

def criar_post(oferta: dict) -> int:
    """Registra a tentativa ANTES de enviar; o id vira o subId do link."""

    with _conectar() as con:
        cur = con.execute(
            "INSERT INTO posts (item_id, titulo, comissao, status) VALUES (?, ?, ?, 'PENDENTE')",
            (str(oferta["itemId"]), oferta.get("productName"),
             float(oferta.get("commissionRate") or 0)),
        )
        return cur.lastrowid

def marcar_ok(post_id: int, link: str, message_id: int) -> None:
    with _conectar() as con:
        con.execute(
            "UPDATE posts SET status='OK', link=?, message_id=? WHERE id=?",
            (link, message_id, post_id),
        )

def marcar_falha(post_id: int, erro: str) -> None:
    with _conectar() as con:
        con.execute("UPDATE posts SET status='FALHA', erro=? WHERE id=?", (erro[:300], post_id))

def bloqueados(dias: int) -> set[str]:
    """Itens que não devem ser postados agora: postados nos últimos N dias
    (PENDENTE conta, pois pode ter sido enviado) ou que falharam nas últimas 24h."""
    with _conectar() as con:
        linhas = con.execute(
            """SELECT DISTINCT item_id FROM posts
               WHERE (status IN ('OK', 'PENDENTE') AND criado_em >= datetime('now','localtime', ?))
                  OR (status = 'FALHA' AND criado_em >= datetime('now','localtime','-1 day'))""",
            (f"-{int(dias)} days",),
        ).fetchall()
    return {l["item_id"] for l in linhas}

def resumo() -> dict:
    with _conectar() as con:
        def contar(where: str) -> int:
            return con.execute(f"SELECT COUNT(*) FROM posts WHERE {where}").fetchone()[0]

        return {
            "hoje": contar("status='OK' AND date(criado_em)=date('now','localtime')"),
            "semana": contar("status='OK' AND criado_em >= datetime('now','localtime','-7 days')"),
            "total": contar("status='OK'"),
            "falhas_hoje": contar("status='FALHA' AND date(criado_em)=date('now','localtime')"),
        }

def ultimos(n: int = 8) -> list[dict]:
    with _conectar() as con:
        return [dict(l) for l in con.execute(
            "SELECT * FROM posts ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()]

def _id_do_post(utm_content: str | None) -> int | None:
    """Acha o 'p123' (subId do link) no utmContent, seja qual for o separador."""
    for pedaco in re.split(r"[^A-Za-z0-9]+", utm_content or ""):
        if re.fullmatch(r"p\d+", pedaco):
            return int(pedaco[1:])
    return None

def resumir_conversoes(conversoes: list[dict]) -> dict:
    """Totais do relatório de afiliado e ranking de ofertas (via subId do link)."""

    pedidos, comissao = 0, 0.0
    por_status: dict[str, int] = {}
    por_post: dict[int | None, dict] = {}

    for c in conversoes:
        ordens = c.get("orders") or []
        qtd = len(ordens) or 1
        valor = float(c.get("totalCommission") or 0)

        pedidos += qtd
        comissao += valor
        for o in ordens:
            status = o.get("orderStatus") or "?"
            por_status[status] = por_status.get(status, 0) + 1

        grupo = por_post.setdefault(_id_do_post(c.get("utmContent")), {"pedidos": 0, "comissao": 0.0})
        grupo["pedidos"] += qtd
        grupo["comissao"] += valor

    ids = [i for i in por_post if i is not None]
    titulos = {}
    if ids:
        with _conectar() as con:
            marcas = ",".join("?" * len(ids))
            titulos = {
                l["id"]: l["titulo"]
                for l in con.execute(f"SELECT id, titulo FROM posts WHERE id IN ({marcas})", ids)
            }

    ranking = [
        {
            "titulo": titulos.get(i) or ("Sem rastreio" if i is None else f"Post #{i}"),
            **dados,
        }
        for i, dados in por_post.items()
    ]
    ranking.sort(key=lambda r: r["comissao"], reverse=True)

    return {"pedidos": pedidos, "comissao": comissao, "por_status": por_status, "ranking": ranking}
