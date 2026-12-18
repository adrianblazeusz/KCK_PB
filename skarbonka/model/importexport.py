"""Eksport i import danych: CSV (transakcje) oraz JSON (pełna kopia zapasowa)."""
from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

from .entities import Account, Category, Interval, Kind, RecurringRule, Transaction
from .money import amount_input_text, parse_amount
from .repository import Repository

CSV_FIELDS = ["data", "typ", "kwota", "waluta", "kurs", "kategoria", "ikona", "konto", "opis"]


def export_csv(repo: Repository, path: Path) -> int:
    cats = {c.id: c for c in repo.categories()}
    accs = {a.id: a for a in repo.accounts()}
    txs = repo.transactions()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, CSV_FIELDS, delimiter=";")
        writer.writeheader()
        for t in reversed(txs):
            cat = cats.get(t.category_id)
            writer.writerow({
                "data": t.date.isoformat(), "typ": t.kind.value,
                "kwota": amount_input_text(t.amount_cents), "waluta": t.currency,
                "kurs": f"{t.rate:.4f}", "kategoria": cat.name if cat else "",
                "ikona": cat.icon if cat else "",
                "konto": accs[t.account_id].name if t.account_id in accs else "",
                "opis": t.note,
            })
    return len(txs)


def import_csv(repo: Repository, path: Path) -> int:
    """Dopisuje transakcje z pliku CSV. Brakujące kategorie i konta są tworzone."""
    cats = {(c.name.lower(), c.kind): c for c in repo.categories()}
    accs = {a.name.lower(): a for a in repo.accounts()}
    new: list[Transaction] = []
    with path.open(encoding="utf-8") as fh:
        sample = fh.read(2048)
        fh.seek(0)
        delimiter = ";" if sample.count(";") >= sample.count(",") else ","
        for lineno, row in enumerate(csv.DictReader(fh, delimiter=delimiter), start=2):
            try:
                kind = Kind(row["typ"].strip())
                cents = parse_amount(row["kwota"])
                d = date.fromisoformat(row["data"].strip())
            except (KeyError, ValueError) as exc:
                raise ValueError(f"Błąd w wierszu {lineno}: {exc}") from exc
            cname = (row.get("kategoria") or "Inne").strip()
            cat = cats.get((cname.lower(), kind))
            if cat is None:
                cat = repo.add_category(Category(None, cname, row.get("ikona") or "•", kind))
                cats[(cname.lower(), kind)] = cat
            aname = (row.get("konto") or "Gotówka").strip()
            acc = accs.get(aname.lower())
            if acc is None:
                acc = repo.add_account(Account(None, aname))
                accs[aname.lower()] = acc
            new.append(Transaction(None, kind, cents, (row.get("waluta") or "PLN").upper(),
                                   float(row.get("kurs") or 1.0), d, cat.id, acc.id,
                                   row.get("opis") or ""))
    repo.add_transactions(new)
    return len(new)


def export_json(repo: Repository, path: Path) -> int:
    txs = repo.transactions()
    data = {
        "format": "skarbonka", "version": 1,
        "categories": [{"id": c.id, "name": c.name, "icon": c.icon, "kind": c.kind.value}
                       for c in repo.categories()],
        "accounts": [{"id": a.id, "name": a.name, "initial_cents": a.initial_cents}
                     for a in repo.accounts()],
        "budgets": [{"category_id": b.category_id, "limit_cents": b.limit_cents}
                    for b in repo.budgets()],
        "recurring": [{"kind": r.kind.value, "amount_cents": r.amount_cents,
                       "currency": r.currency, "category_id": r.category_id,
                       "account_id": r.account_id, "note": r.note,
                       "interval": r.interval.value, "next_date": r.next_date.isoformat(),
                       "active": r.active} for r in repo.recurring()],
        "transactions": [{"kind": t.kind.value, "amount_cents": t.amount_cents,
                          "currency": t.currency, "rate": t.rate,
                          "date": t.date.isoformat(), "category_id": t.category_id,
                          "account_id": t.account_id, "note": t.note} for t in txs],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(txs)


def import_json(repo: Repository, path: Path) -> int:
    """Odtwarza pełną kopię zapasową. Zastępuje bieżące dane."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "skarbonka":
        raise ValueError("To nie jest plik kopii zapasowej Skarbonki")
    repo.wipe()
    for c in data["categories"]:
        repo.add_category(Category(c["id"], c["name"], c["icon"], Kind(c["kind"])))
    for a in data["accounts"]:
        repo.add_account(Account(a["id"], a["name"], a.get("initial_cents", 0)))
    for b in data.get("budgets", []):
        repo.set_budget(b["category_id"], b["limit_cents"])
    for r in data.get("recurring", []):
        repo.add_recurring(RecurringRule(
            None, Kind(r["kind"]), r["amount_cents"], r["currency"], r["category_id"],
            r["account_id"], r["note"], Interval(r["interval"]),
            date.fromisoformat(r["next_date"]), r.get("active", True)))
    repo.add_transactions([
        Transaction(None, Kind(t["kind"]), t["amount_cents"], t["currency"], t["rate"],
                    date.fromisoformat(t["date"]), t["category_id"], t["account_id"],
                    t["note"]) for t in data["transactions"]])
    return len(data["transactions"])
