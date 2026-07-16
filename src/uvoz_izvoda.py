import os
import pandas as pd
import hashlib

def _norm(x) -> str:
    return str(x).strip().upper()

def odredi_kategoriju(opis: str) -> str:
    o = (opis or "").lower()

    hrana = [
        "konzum", "spar", "lidl", "kaufland", "plodine", "pekara","mcdonald", "kfc", "glovo","bedem", "santa maria", "raj", 
        "garestin", "verglec", "nobel","stari grad", "stari orah", "river pub", "palatin", "the family",
        "angelus", "p'alapassion", "pizza house", "pizzeria", "restoran", "studenski", "vindija", "wolt", "bolt food", "burger king", 
        "subway", "dominos",
        "pizza cut", "food", "bistro", "grill", "caffe restoran",
        "canteen", "menza", "trgovina", "market", "supermarket",
        "fresh", "butik hrane", "mesnica", "ribarnica", "voce",
        "povrce" ]

    gorivo = ["ina", "tifon", "petrol", "crodux", "benz", "shell", "lukoil", "omv", "fuel", "diesel",
                "eurosuper", "autoplin", "tank", "benzinska",
                "pumpa", "gorivo", "gas station", "energy",
                "ev punjenje", "punionica", "charging",
                "elektricno vozilo", "ev station", "petrol station",
                "auto gorivo", "fuel stop", "ryanair", "croatia airlines", "lufthansa",
                "wizzair", "easyjet", "airbnb", "booking",
                "hotel", "hostel", "apartman",
                "flixbus", "vlak", "autobus", "uber",
                "bolt", "taxi",
                "autocesta", "cestarina", "toll",
                "travel", "trip", "flight"]

    rezije = ["hep", "holding", "vodoopskrba", "plin", "komunal", "a1", "tele2", "telemach", "ht", "bonbon", "internet", "telefon", 
                "struja", "racun", "vodovod", "odvodnja",
                "komunalije", "tv pretplata", "hbo", "netflix",
                "spotify", "streaming", "pretplata", "subscription",
                "stanarina", "najam", "rent", "utility",
                "mobitel", "telekom", "broadband", "wifi"]

    odjeca = ["zara", "h&m", "hm", "bershka", "pull&bear", "reserved", "nike", "adidas", "puma", "new yorker",
            "c&a", "sinsay", "mango", "decathlon",
            "under armour", "reebok", "foot locker",
            "snipes", "about you", "zalando", "fashion",
            "clothes", "apparel", "butik", "odjeca",
            "wardrobe", "tekstila", "lumini","nike", "adidas", "puma", "reebok", "under armour","decathlon", "sport vision", 
            "intersport", "buzz","supernova", "new yorker","sinsay","mango","c&a","takko", "kik","pepco",]

    kafici = ["strauss", "culpa", "gossip bar", "maps", "mabis", "aleja", "the game", "vivas bar", "train", "ritz", "iqbar",
              "caffe", "coffee", "bar", "pub",
            "starbucks", "costa", "nescafe", "espresso",
            "brew", "lounge", "cocktail", "night bar",
            "club", "hookah", "shisha", "kavana",
            "coffee shop", "drink", "beverage",
            "taproom", "bistro bar"]

    zdravlje = ["ljekarna", "apoteka", "pharmacy", "poliklinika", "doktor", "ordinacija",
                "dental", "zub", "zubar", "clinic",
                "hospital", "medic", "laboratorij",
                "fizio", "fizioterapija", "terapija",
                "pregled", "ambulanta", "medicina",
                "health", "vitamini", "supplement",
                "fitness", "teretana", "gym", "wellness"]

    banka = ["naknada", "provizija", "kamata"]

    if any(k in o for k in hrana):
        return "Hrana"
    if any(k in o for k in gorivo):
        return "Gorivo i putovanja"
    if any(k in o for k in rezije):
        return "Rezije i stanarina"
    if any(k in o for k in odjeca):
        return "Odjeća"
    if any(k in o for k in kafici):
        return "Kafici i zabava"
    if any(k in o for k in zdravlje):
        return "Zdravlje i ljepota "
    if any(k in o for k in banka):
        return "Banka"

    return "Ostalo"


def procitaj_excel_transakcije(putanja: str):
    ext = os.path.splitext(putanja)[1].lower()

    if ext == ".xls":
        df = pd.read_excel(putanja, engine="xlrd", header=None)
    else:
        df = pd.read_excel(putanja, engine="openpyxl", header=None)

    if df is None or df.empty:
        return []

    # TRAŽI REDAK KOJI SADRŽI ZAGLVALJA KAO I NASLOVI ATRIBUTA U TABLICI BAZE PODATAKA 
    header_i = None
    for i in range(len(df)):
        red = [_norm(v) for v in df.iloc[i].tolist()]
        if "DATUM" in red and "IZNOS" in red:
            header_i = i
            break

    if header_i is None:
        raise ValueError("Ne mogu pronaći zaglavlje (DATUM/IZNOS) u PBZ Excelu.")

    # POSTAVLJANJE NAZIVA STUPACA 
    nazivi = [str(v).strip() for v in df.iloc[header_i].tolist()]
    tablica = df.iloc[header_i + 1:].copy()
    tablica.columns = nazivi

    # OBVEZNI STUPCI U PBZ IZVODU
    if "DATUM" not in tablica.columns or "IZNOS" not in tablica.columns:
        raise ValueError(f"Nedostaju stupci DATUM/IZNOS. Stupci: {list(tablica.columns)}")

    # OPCIONALNI STUPCI 
    ima_opis = "OPIS PLAĆANJA" in tablica.columns
    ima_vrsta = "VRSTA TRANSAKCIJE" in tablica.columns

    transakcije = []

    for _, r in tablica.iterrows():
        datum = pd.to_datetime(r.get("DATUM"), errors="coerce")
        if pd.isna(datum):
            continue
        datum_str = datum.strftime("%Y-%m-%d")

        try:
            iznos = float(r.get("IZNOS"))
        except Exception:
            continue

        if iznos < 0:
            tip = "rashod"
            iznos = abs(iznos)
        else:
            tip = "prihod"

        opis = ""
        if ima_opis:
            v = r.get("OPIS PLAĆANJA")
            if not pd.isna(v):
                opis = str(v).strip()

        # ako nema opisa, probaj iz vrste transakcije
        if not opis and ima_vrsta:
            v = r.get("VRSTA TRANSAKCIJE")
            if not pd.isna(v):
                opis = str(v).strip()

        kategorija = odredi_kategoriju(opis)

        kljuc_raw = f"{datum_str}|{iznos:.2f}|{tip}|{opis}|{_}"
        izvor_kljuc = hashlib.sha1(kljuc_raw.encode("utf-8")).hexdigest()

        transakcije.append({
            "datum": datum_str,
            "iznos": iznos,
            "tip": tip,
            "kategorija": kategorija,
            "opis": opis,
            "izvor": "pbz",
            "izvor_kljuc": izvor_kljuc
        })

    return transakcije

