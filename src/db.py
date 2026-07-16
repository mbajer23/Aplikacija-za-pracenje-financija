import sqlite3
from typing import Optional, List, Dict, Any

PUTANJA_BAZE = "data/finance.db"



def dohvati_vezu() -> sqlite3.Connection:
    veza = sqlite3.connect(PUTANJA_BAZE)
    veza.row_factory = sqlite3.Row
    return veza


def inicijaliziraj_bazu() -> None:
    """
    Kreira tablicu 'transakcije' ako ne postoji.
    Baza (finance.db) će se automatski napraviti u folderu projekta.
    """
    with dohvati_vezu() as veza:
        veza.execute("""
        CREATE TABLE IF NOT EXISTS transakcije (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT NOT NULL,
            iznos REAL NOT NULL,
            tip TEXT NOT NULL,
            kategorija TEXT,
            opis TEXT,
            izvor TEXT,
            izvor_kljuc TEXT UNIQUE
        )
        
        """)

        veza.execute("CREATE INDEX IF NOT EXISTS idx_transakcije_datum ON transakcije(datum);")
        veza.execute("CREATE INDEX IF NOT EXISTS idx_transakcije_tip ON transakcije(tip);")
        veza.execute("CREATE INDEX IF NOT EXISTS idx_transakcije_kategorija ON transakcije(kategorija);")


def dodaj_transakciju(datum, iznos, tip, kategorija, opis):
    with dohvati_vezu() as veza:
        cur = veza.execute(
            """
            INSERT INTO transakcije (datum, iznos, tip, kategorija, opis, izvor, izvor_kljuc)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (datum, iznos, tip, kategorija, opis, None, None),
        )
        return cur.lastrowid


def dohvati_transakcije():
    with dohvati_vezu() as veza:
        redovi = veza.execute(
            "SELECT * FROM transakcije ORDER BY datum DESC, id DESC"
        ).fetchall()
        return [dict(red) for red in redovi]

def dohvati_sazetak():
    prihod = 0.0
    rashod = 0.0

    with dohvati_vezu() as veza:
        redovi = veza.execute(
            "SELECT tip, SUM(iznos) AS ukupno FROM transakcije GROUP BY tip"
        ).fetchall()

        for red in redovi:
            if red["tip"] == "prihod":
                prihod = red["ukupno"] or 0
            elif red["tip"] == "rashod":
                rashod = red["ukupno"] or 0

    return {
        "prihod": prihod,
        "rashod": rashod,
        "saldo": prihod - rashod
    }


def dohvati_transakcije_za_mjesec(godina: int, mjesec: int):
    mjesec_str = f"{mjesec:02d}"
    datum_od = f"{godina}-{mjesec_str}-01"

    if mjesec == 12:
        datum_do = f"{godina + 1}-01-01"
    else:
        datum_do = f"{godina}-{mjesec + 1:02d}-01"

    with dohvati_vezu() as veza:
        redovi = veza.execute(
            """
            SELECT * FROM transakcije
            WHERE datum >= ? AND datum < ?
            ORDER BY datum DESC, id DESC
            """,
            (datum_od, datum_do)
        ).fetchall()
        return [dict(red) for red in redovi]


def dodaj_vise_transakcija(transakcije):
    if not transakcije:
        return 0

    with dohvati_vezu() as veza:
        prije = veza.total_changes

        veza.executemany(
            """
            INSERT OR IGNORE INTO transakcije
            (datum, iznos, tip, kategorija, opis, izvor, izvor_kljuc)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    t["datum"],
                    t["iznos"],
                    t["tip"],
                    t["kategorija"],
                    t.get("opis", ""),
                    t.get("izvor", None),
                    t.get("izvor_kljuc", None),
                )
                for t in transakcije
            ],
        )

        nakon = veza.total_changes
        return nakon - prije

def obrisi_transakciju(id_transakcije: int):
    with dohvati_vezu() as veza:
        veza.execute(
            "DELETE FROM transakcije WHERE id = ?",
            (id_transakcije,)
        )

def obrisi_sve_transakcije():
    with dohvati_vezu() as veza:
        veza.execute("DELETE FROM transakcije")

def azuriraj_transakciju(id_transakcije: int, datum: str, iznos: float, tip: str, kategorija: str, opis: str):
    with dohvati_vezu() as veza:
        veza.execute(
            """
            UPDATE transakcije
            SET datum = ?, iznos = ?, tip = ?, kategorija = ?, opis = ?
            WHERE id = ?
            """,
            (datum, iznos, tip, kategorija, opis, id_transakcije)
        )

        
def dohvati_prihod_rashod_po_mjesecima(godina: int):
    datum_od = f"{godina}-01-01"
    datum_do = f"{godina + 1}-01-01"

    with dohvati_vezu() as veza:
        redovi = veza.execute(
            """
            SELECT
                CAST(SUBSTR(datum, 6, 2) AS INTEGER) AS mjesec,
                SUM(CASE WHEN tip = 'prihod' THEN iznos ELSE 0 END) AS prihod,
                SUM(CASE WHEN tip = 'rashod' THEN iznos ELSE 0 END) AS rashod
            FROM transakcije
            WHERE datum >= ? AND datum < ?
            GROUP BY CAST(SUBSTR(datum, 6, 2) AS INTEGER)
            ORDER BY mjesec
            """,
            (datum_od, datum_do)
        ).fetchall()

        return [dict(r) for r in redovi]
