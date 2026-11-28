import sqlite3
from datetime import datetime, timezone

DB = "sol_hunter.db"
STARTING_CASH = 15.0

def _conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS account (
            id INTEGER PRIMARY KEY CHECK(id=1), cash REAL NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, address TEXT,
            amount_usd REAL, entry_price REAL, quantity REAL, opened_at TEXT,
            status TEXT DEFAULT 'OPEN', exit_price REAL, pnl_usd REAL, closed_at TEXT)""")
        row = c.execute("SELECT cash FROM account WHERE id=1").fetchone()
        if row is None:
            c.execute("INSERT INTO account(id,cash) VALUES(1,?)", (STARTING_CASH,))

def portfolio_summary():
    with _conn() as c:
        cash = c.execute("SELECT cash FROM account WHERE id=1").fetchone()["cash"]
        opened = c.execute("SELECT COUNT(*) n FROM positions WHERE status='OPEN'").fetchone()["n"]
        closed = c.execute("SELECT COUNT(*) n, COALESCE(SUM(pnl_usd),0) pnl FROM positions WHERE status='CLOSED'").fetchone()
    return {"cash": cash, "open_positions": opened, "closed_trades": closed["n"], "realized_pnl": closed["pnl"]}

def get_positions():
    with _conn() as c:
        return [dict(x) for x in c.execute("SELECT * FROM positions WHERE status='OPEN' ORDER BY opened_at DESC").fetchall()]

def get_history():
    with _conn() as c:
        return [dict(x) for x in c.execute("SELECT symbol,address,amount_usd,entry_price,exit_price,pnl_usd,opened_at,closed_at FROM positions WHERE status='CLOSED' ORDER BY closed_at DESC").fetchall()]

def open_paper_position(candidate, amount_usd):
    price = float(candidate.get("price_usd") or 0)
    if price <= 0:
        raise ValueError("Invalid token price.")
    if amount_usd <= 0:
        raise ValueError("Investment must be positive.")
    with _conn() as c:
        cash = c.execute("SELECT cash FROM account WHERE id=1").fetchone()["cash"]
        if amount_usd > cash:
            raise ValueError("Not enough paper cash.")
        c.execute("UPDATE account SET cash=cash-? WHERE id=1", (amount_usd,))
        c.execute("""INSERT INTO positions(symbol,address,amount_usd,entry_price,quantity,opened_at)
                     VALUES(?,?,?,?,?,?)""",
                  (candidate.get("symbol"), candidate.get("address"), amount_usd,
                   price, amount_usd / price, datetime.now(timezone.utc).isoformat()))

def close_paper_position(position_id, exit_price):
    if exit_price <= 0:
        raise ValueError("Exit price must be positive.")
    with _conn() as c:
        p = c.execute("SELECT * FROM positions WHERE id=? AND status='OPEN'", (position_id,)).fetchone()
        if p is None:
            raise ValueError("Open paper position not found.")
        proceeds = p["quantity"] * exit_price
        pnl = proceeds - p["amount_usd"]
        c.execute("UPDATE account SET cash=cash+? WHERE id=1", (proceeds,))
        c.execute("""UPDATE positions SET status='CLOSED',exit_price=?,pnl_usd=?,closed_at=?
                     WHERE id=?""",
                  (exit_price, pnl, datetime.now(timezone.utc).isoformat(), position_id))
