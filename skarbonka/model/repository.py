"""Warstwa trwałości danych: SQLite (moduł standardowy ``sqlite3``)."""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from .entities import (
    Account, Budget, Category, Interval, Kind, Rate, RecurringRule, Transaction,
)

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    icon  TEXT NOT NULL DEFAULT '•',
    kind  TEXT NOT NULL CHECK (kind IN ('expense', 'income'))
);
CREATE TABLE IF NOT EXISTS accounts (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    initial_cents INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY,
    kind         TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    currency     TEXT NOT NULL DEFAULT 'PLN',
    rate         REAL NOT NULL DEFAULT 1.0,
    date         TEXT NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    account_id   INTEGER NOT NULL REFERENCES accounts(id),
    note         TEXT NOT NULL DEFAULT '',
    recurring_id INTEGER
);
CREATE INDEX IF NOT EXISTS ix_tx_date ON transactions(date);
CREATE TABLE IF NOT EXISTS budgets (
    category_id INTEGER PRIMARY KEY REFERENCES categories(id) ON DELETE CASCADE,
    limit_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS recurring (
    id           INTEGER PRIMARY KEY,
    kind         TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    currency     TEXT NOT NULL,
    category_id  INTEGER NOT NULL,
    account_id   INTEGER NOT NULL,
    note         TEXT NOT NULL DEFAULT '',
    interval     TEXT NOT NULL,
    next_date    TEXT NOT NULL,
    active       INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS rates (
    code           TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    mid            REAL NOT NULL,
    prev_mid       REAL,
    effective_date TEXT NOT NULL,
    source         TEXT NOT NULL DEFAULT 'nbp'
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Repository:
    """Repozytorium wszystkich encji. Jedno połączenie SQLite na instancję."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.set_meta("schema_version", str(SCHEMA_VERSION))
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ---------------------------------------------------------------- meta
    def get_meta(self, key: str, default: str | None = None) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_meta(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        self.conn.commit()

    def is_empty(self) -> bool:
        return self.conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0

    def wipe(self) -> None:
        for table in ("transactions", "budgets", "recurring", "categories", "accounts"):
            self.conn.execute(f"DELETE FROM {table}")
        self.conn.commit()

    # ---------------------------------------------------------- categories
    @staticmethod
    def _category(row: sqlite3.Row) -> Category:
        return Category(row["id"], row["name"], row["icon"], Kind(row["kind"]))

    def categories(self) -> list[Category]:
        rows = self.conn.execute("SELECT * FROM categories ORDER BY kind, name")
        return [self._category(r) for r in rows]

    def add_category(self, c: Category) -> Category:
        cur = self.conn.execute(
            "INSERT INTO categories(id, name, icon, kind) VALUES(?, ?, ?, ?)",
            (c.id, c.name, c.icon, c.kind.value))
        self.conn.commit()
        return Category(cur.lastrowid, c.name, c.icon, c.kind)

    def update_category(self, c: Category) -> None:
        self.conn.execute("UPDATE categories SET name=?, icon=?, kind=? WHERE id=?",
                          (c.name, c.icon, c.kind.value, c.id))
        self.conn.commit()

    def delete_category(self, cat_id: int) -> None:
        self.conn.execute("DELETE FROM budgets WHERE category_id=?", (cat_id,))
        self.conn.execute("DELETE FROM categories WHERE id=?", (cat_id,))
        self.conn.commit()

    def category_in_use(self, cat_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM transactions WHERE category_id=? LIMIT 1", (cat_id,)).fetchone()
        return row is not None

    # ------------------------------------------------------------ accounts
    def accounts(self) -> list[Account]:
        rows = self.conn.execute("SELECT * FROM accounts ORDER BY id")
        return [Account(r["id"], r["name"], r["initial_cents"]) for r in rows]

    def add_account(self, a: Account) -> Account:
        cur = self.conn.execute(
            "INSERT INTO accounts(id, name, initial_cents) VALUES(?, ?, ?)",
            (a.id, a.name, a.initial_cents))
        self.conn.commit()
        return Account(cur.lastrowid, a.name, a.initial_cents)

    def delete_account(self, acc_id: int) -> None:
        self.conn.execute("DELETE FROM accounts WHERE id=?", (acc_id,))
        self.conn.commit()

    def account_in_use(self, acc_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM transactions WHERE account_id=? LIMIT 1", (acc_id,)).fetchone()
        return row is not None

    # -------------------------------------------------------- transactions
    @staticmethod
    def _tx(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=row["id"], kind=Kind(row["kind"]), amount_cents=row["amount_cents"],
            currency=row["currency"], rate=row["rate"],
            date=date.fromisoformat(row["date"]), category_id=row["category_id"],
            account_id=row["account_id"], note=row["note"],
            recurring_id=row["recurring_id"])

    def transactions(self, date_from: date | None = None,
                     date_to: date | None = None) -> list[Transaction]:
        sql, args = "SELECT * FROM transactions WHERE 1=1", []
        if date_from:
            sql += " AND date >= ?"
            args.append(date_from.isoformat())
        if date_to:
            sql += " AND date <= ?"
            args.append(date_to.isoformat())
        sql += " ORDER BY date DESC, id DESC"
        return [self._tx(r) for r in self.conn.execute(sql, args)]

    def get_transaction(self, tx_id: int) -> Transaction | None:
        row = self.conn.execute("SELECT * FROM transactions WHERE id=?", (tx_id,)).fetchone()
        return self._tx(row) if row else None

    def add_transaction(self, t: Transaction) -> Transaction:
        cur = self.conn.execute(
            "INSERT INTO transactions(id, kind, amount_cents, currency, rate, date, "
            "category_id, account_id, note, recurring_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (t.id, t.kind.value, t.amount_cents, t.currency, t.rate, t.date.isoformat(),
             t.category_id, t.account_id, t.note, t.recurring_id))
        self.conn.commit()
        return t.copy(id=cur.lastrowid)

    def add_transactions(self, items: list[Transaction]) -> None:
        self.conn.executemany(
            "INSERT INTO transactions(kind, amount_cents, currency, rate, date, "
            "category_id, account_id, note, recurring_id) VALUES(?,?,?,?,?,?,?,?,?)",
            [(t.kind.value, t.amount_cents, t.currency, t.rate, t.date.isoformat(),
              t.category_id, t.account_id, t.note, t.recurring_id) for t in items])
        self.conn.commit()

    def update_transaction(self, t: Transaction) -> None:
        self.conn.execute(
            "UPDATE transactions SET kind=?, amount_cents=?, currency=?, rate=?, date=?, "
            "category_id=?, account_id=?, note=?, recurring_id=? WHERE id=?",
            (t.kind.value, t.amount_cents, t.currency, t.rate, t.date.isoformat(),
             t.category_id, t.account_id, t.note, t.recurring_id, t.id))
        self.conn.commit()

    def delete_transaction(self, tx_id: int) -> None:
        self.conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
        self.conn.commit()

    def account_totals(self) -> dict[int, int]:
        """Suma (przychody - wydatki) w PLN dla każdego konta."""
        rows = self.conn.execute(
            "SELECT account_id, SUM(CASE WHEN kind='income' THEN 1 ELSE -1 END "
            "* ROUND(amount_cents * rate)) AS s FROM transactions GROUP BY account_id")
        return {r["account_id"]: int(r["s"] or 0) for r in rows}

    # ------------------------------------------------------------- budgets
    def budgets(self) -> list[Budget]:
        rows = self.conn.execute("SELECT * FROM budgets")
        return [Budget(r["category_id"], r["limit_cents"]) for r in rows]

    def set_budget(self, category_id: int, limit_cents: int | None) -> None:
        if limit_cents is None or limit_cents <= 0:
            self.conn.execute("DELETE FROM budgets WHERE category_id=?", (category_id,))
        else:
            self.conn.execute(
                "INSERT INTO budgets(category_id, limit_cents) VALUES(?, ?) "
                "ON CONFLICT(category_id) DO UPDATE SET limit_cents=excluded.limit_cents",
                (category_id, limit_cents))
        self.conn.commit()

    # ----------------------------------------------------------- recurring
    @staticmethod
    def _rule(r: sqlite3.Row) -> RecurringRule:
        return RecurringRule(
            id=r["id"], kind=Kind(r["kind"]), amount_cents=r["amount_cents"],
            currency=r["currency"], category_id=r["category_id"],
            account_id=r["account_id"], note=r["note"], interval=Interval(r["interval"]),
            next_date=date.fromisoformat(r["next_date"]), active=bool(r["active"]))

    def recurring(self) -> list[RecurringRule]:
        return [self._rule(r) for r in self.conn.execute(
            "SELECT * FROM recurring ORDER BY next_date")]

    def add_recurring(self, r: RecurringRule) -> RecurringRule:
        cur = self.conn.execute(
            "INSERT INTO recurring(id, kind, amount_cents, currency, category_id, account_id, "
            "note, interval, next_date, active) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (r.id, r.kind.value, r.amount_cents, r.currency, r.category_id, r.account_id,
             r.note, r.interval.value, r.next_date.isoformat(), int(r.active)))
        self.conn.commit()
        r.id = cur.lastrowid
        return r

    def update_recurring(self, r: RecurringRule) -> None:
        self.conn.execute(
            "UPDATE recurring SET next_date=?, active=? WHERE id=?",
            (r.next_date.isoformat(), int(r.active), r.id))
        self.conn.commit()

    def delete_recurring(self, rule_id: int) -> None:
        self.conn.execute("DELETE FROM recurring WHERE id=?", (rule_id,))
        self.conn.commit()

    # --------------------------------------------------------------- rates
    def rates(self) -> list[Rate]:
        rows = self.conn.execute("SELECT * FROM rates ORDER BY code")
        return [Rate(r["code"], r["name"], r["mid"], r["prev_mid"],
                     r["effective_date"], r["source"]) for r in rows]

    def save_rates(self, rates: list[Rate]) -> None:
        self.conn.executemany(
            "INSERT INTO rates(code, name, mid, prev_mid, effective_date, source) "
            "VALUES(?,?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET name=excluded.name, "
            "mid=excluded.mid, prev_mid=excluded.prev_mid, "
            "effective_date=excluded.effective_date, source=excluded.source",
            [(r.code, r.name, r.mid, r.prev_mid, r.effective_date, r.source) for r in rates])
        self.conn.commit()
