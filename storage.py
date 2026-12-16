"""SQLite audit log for odds snapshots, closing prices, CLV, and settled P&L."""
import sqlite3
from pathlib import Path

class Store:
    def __init__(self, path="bens_ai.sqlite3"):
        self.db = sqlite3.connect(Path(path))
        self.db.execute("""CREATE TABLE IF NOT EXISTS odds_snapshots (
            id INTEGER PRIMARY KEY, fixture_id TEXT NOT NULL, market TEXT NOT NULL,
            selection TEXT NOT NULL, odds REAL NOT NULL, captured_at TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS bets (
            id INTEGER PRIMARY KEY, fixture_id TEXT NOT NULL, market TEXT NOT NULL,
            selection TEXT NOT NULL, odds REAL NOT NULL, probability REAL NOT NULL,
            stake REAL NOT NULL, placed_at TEXT NOT NULL, closing_odds REAL,
            settled_at TEXT, outcome TEXT, pnl REAL)""")
        self.db.commit()

    def snapshot(self, fixture_id, market, selection, odds, captured_at):
        self.db.execute("INSERT INTO odds_snapshots(fixture_id,market,selection,odds,captured_at) VALUES(?,?,?,?,?)",
                        (fixture_id, market, selection, odds, captured_at))
        self.db.commit()

    def record_bet(self, fixture_id, market, selection, odds, probability, stake, placed_at):
        cur = self.db.execute("INSERT INTO bets(fixture_id,market,selection,odds,probability,stake,placed_at) VALUES(?,?,?,?,?,?,?)",
                              (fixture_id, market, selection, odds, probability, stake, placed_at))
        self.db.commit()
        return cur.lastrowid

    def set_closing_odds(self, bet_id, closing_odds):
        if closing_odds <= 1: raise ValueError("Closing decimal odds must be > 1")
        self.db.execute("UPDATE bets SET closing_odds=? WHERE id=?", (closing_odds, bet_id))
        self.db.commit()

    def clv(self, bet_id):
        row = self.db.execute("SELECT odds,closing_odds FROM bets WHERE id=?", (bet_id,)).fetchone()
        if not row: raise KeyError(bet_id)
        opening, closing = row
        if closing is None: return None
        return opening / closing - 1.0

    def settle(self, bet_id, outcome, settled_at):
        row = self.db.execute("SELECT odds,stake FROM bets WHERE id=?", (bet_id,)).fetchone()
        if not row: raise KeyError(bet_id)
        odds, stake = row
        if outcome not in ("win", "loss", "void"): raise ValueError("outcome must be win, loss, or void")
        pnl = stake*(odds-1) if outcome == "win" else (-stake if outcome == "loss" else 0.0)
        self.db.execute("UPDATE bets SET outcome=?,settled_at=?,pnl=? WHERE id=?", (outcome,settled_at,pnl,bet_id))
        self.db.commit()
        return pnl

    def close(self):
        self.db.close()
