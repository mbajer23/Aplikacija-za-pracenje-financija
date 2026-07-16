import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
from tkinter import PhotoImage


from .db import (
    inicijaliziraj_bazu,
    dodaj_transakciju,
    dodaj_vise_transakcija,
    dohvati_transakcije_za_mjesec,
    azuriraj_transakciju,
    obrisi_transakciju,
    obrisi_sve_transakcije,
    dohvati_prihod_rashod_po_mjesecima,
)

from .uvoz_izvoda import procitaj_excel_transakcije
from .grafovi import (
    prikazi_graf_potrosnje as prikazi_graf_potrosnje_prozor,
    prikazi_graf_prihod_rashod as prikazi_graf_prihod_rashod_prozor,
)


class Aplikacija(tk.Tk):
    def __init__(self):
        super().__init__()
        self.withdraw() 
        self.title("Praćenje osobnih financija")
        self.update_idletasks()
        sirina = 1100
        visina = 700
        self.geometry(f"{sirina}x{visina}")
        self.after(50, lambda: self._centriraj_prozor_windows(sirina, visina))
        self._centriraj_prozor_windows(sirina, visina)
        self.deiconify() 

        # Stil aplikacije 
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self.style.configure("Bold.TLabelframe.Label", font=("Segoe UI", 10, "bold"))

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.container = ttk.Frame(self, padding=12)
        self.container.grid(row=0, column=0, sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(3, weight=1)  # tablica rasteže

        inicijaliziraj_bazu()

        self.ikone = {}

        base = os.path.dirname(os.path.abspath(__file__))
        slike_dir = os.path.abspath(os.path.join(base, "..", "slike"))

        def load_icon(filename: str):
            path = os.path.join(slike_dir, filename)
            if os.path.exists(path):
                img = PhotoImage(file=path)
                return img.subsample(2, 2)  # smanji ~ na pola
            
            return None

        self.ikone["upload"] = load_icon("upload.png")
        self.ikone["trash"]  = load_icon("trash.png")
        self.ikone["chart"]  = load_icon("chart.png")
        self.ikone["filter"] = load_icon("filter.png")
        self.ikone["check"] = load_icon("check.png").subsample(5, 5)
        self.ikone["edit"]  = load_icon("edit.png").subsample(5, 5)

        # VarVARIJABLE
        self.godina_var = tk.IntVar(value=2026)
        self.mjesec_var = tk.IntVar(value=1)

        self.datum_var = tk.StringVar(value="2026-01-01")
        self.iznos_var = tk.StringVar(value="")
        self.tip_var = tk.StringVar(value="rashod")

        self.kategorije = [
            "Hrana",
            "Gorivo i Putovanja",
            "Režije i Stanarina",
            "Odjeća",
            "Kafići i Zabava",
            "Zdravlje",
            "Banka",
            "Ostalo"
        ]
        self.kategorija_var = tk.StringVar(value="Hrana")
        self.opis_var = tk.StringVar(value="")

        for v in (self.datum_var, self.iznos_var, self.tip_var, self.kategorija_var, self.opis_var):
            v.trace_add("write", self._omoguci_odustani)

        self.filtr_kategorija_var = tk.StringVar(value="Sve")

        # uređivanje
        self.uredjivanje_id = None

        # UI
        self._napravi_filter()
        self._napravi_unos()
        self._napravi_uvoz()
        self._napravi_tablicu()
        self._napravi_donju_traku()

        # Učitavanje transakcija iz baze u tablicu 
        self.osvjezi_tablicu()
        sirina = 1100
        visina = 700
        

    # ---------------- UI SEKCIJE ----------------

    def _napravi_filter(self):
        # Kreiranje okvira koji služi kao gornja traka 
        toolbar = ttk.Frame(self.container, padding=(6, 4))
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        # Lijevi dio (filter)
        lijevo = ttk.Frame(toolbar)
        lijevo.grid(row=0, column=0, sticky="w")

        # Desni dio (grafovi)
        desno = ttk.Frame(toolbar)
        desno.grid(row=0, column=1, sticky="e")

        toolbar.grid_columnconfigure(0, weight=1)
        toolbar.grid_columnconfigure(1, weight=0)

        #Filteri za mjesec, godinu i kategoriju
        ttk.Label(lijevo, text="Godina:").grid(row=0, column=0, padx=(0, 6))
        ttk.Spinbox(lijevo, from_=2000, to=2100, textvariable=self.godina_var, width=6)\
            .grid(row=0, column=1, padx=(0, 14))

        ttk.Label(lijevo, text="Mjesec:").grid(row=0, column=2, padx=(0, 6))
        ttk.Spinbox(lijevo, from_=1, to=12, textvariable=self.mjesec_var, width=4)\
            .grid(row=0, column=3, padx=(0, 14))

        ttk.Label(lijevo, text="Kategorija:").grid(row=0, column=4, padx=(0, 6))
        ttk.Combobox(
            lijevo,
            textvariable=self.filtr_kategorija_var,
            values=["Sve"] + self.kategorije,
            width=16,
            state="readonly"
        ).grid(row=0, column=5, padx=(0, 14))

        ttk.Button(
            lijevo,
            text=" Filtriraj",
            image=self.ikone.get("filter"),
            compound="left",
            command=self.osvjezi_tablicu 
        ).grid(row=0, column=6, padx=(0, 10))

        ttk.Separator(toolbar, orient="vertical").grid(row=0, column=2, sticky="ns", padx=10)

        ttk.Button(
            desno,
            text=" Graf potrošnje",
            image=self.ikone.get("chart"),
            compound="left",
            command=self.prikazi_graf_potrosnje
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            desno,
            text=" Prihod/Rashod",
            image=self.ikone.get("chart"),
            compound="left",
            command=self.prikazi_graf_prihod_rashod
        ).pack(side="left")

   

    def _napravi_unos(self):
        self.okvir_unos = ttk.LabelFrame(
            self.container,
            text="Unos transakcije",
            padding=10,
            style="Bold.TLabelframe"
        )
        okvir = self.okvir_unos
        okvir.grid(row=1, column=0, sticky="ew", pady=(0, 4))

        okvir.grid_columnconfigure(5, weight=1)

        # 1. red sekcije
        ttk.Label(okvir, text="Datum (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
        ttk.Entry(okvir, textvariable=self.datum_var, width=15)\
            .grid(row=0, column=1, padx=8, sticky="w")

        ttk.Label(okvir, text="Iznos (€):").grid(row=0, column=2, sticky="w")
        ttk.Entry(okvir, textvariable=self.iznos_var, width=12)\
            .grid(row=0, column=3, padx=8, sticky="w")

        ttk.Label(okvir, text="Tip:").grid(row=0, column=4, sticky="w")
        ttk.Combobox(
            okvir, textvariable=self.tip_var,
            values=["prihod", "rashod"],
            width=12, state="readonly"
        ).grid(row=0, column=5, padx=8, sticky="w")

        self.btn_dodaj = ttk.Button(okvir, text="Dodaj transakciju", command=self.spremi_transakciju)
        self.btn_dodaj.grid(row=0, column=6, padx=(10, 0), sticky="w")

        # 2. red sekcije 
        ttk.Label(okvir, text="Kategorija:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(
            okvir, textvariable=self.kategorija_var,
            values=self.kategorije, width=18,
            state="readonly"
        ).grid(row=1, column=1, padx=8, pady=(8, 0), sticky="w")

        ttk.Label(okvir, text="Opis:").grid(row=1, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(okvir, textvariable=self.opis_var, width=48)\
            .grid(row=1, column=3, columnspan=3, padx=8, pady=(8, 0), sticky="we")

        self.btn_azuriraj = ttk.Button(okvir, text="Ažuriraj", command=self.azuriraj_odabranu)
        self.btn_azuriraj.state(["disabled"])
        self.btn_azuriraj.grid(row=1, column=6, padx=(10, 0), pady=(8, 0), sticky="w")


    def _napravi_uvoz(self):
        okvir = ttk.LabelFrame(self.container, text="Uvoz i brisanje", padding=10, style="Bold.TLabelframe")
        okvir.grid(row=2, column=0, sticky="ew", pady=(0, 4))

        ttk.Button(
            okvir,
            text=" Učitaj XLS/XLSX",
            image=self.ikone.get("upload"),
            compound="left",
            command=self.ucitaj_excel
        ).grid(row=0, column=0, padx=6, sticky="w")

        ttk.Button(
            okvir,
            text=" Obriši sve",
            image=self.ikone.get("trash"),
            compound="left",
            command=self.obrisi_sve
        ).grid(row=0, column=1, padx=6, sticky="w")

        okvir.grid_columnconfigure(2, weight=1)
        okvir.grid_columnconfigure(3, weight=1)


    def _napravi_tablicu(self):
        okvir = ttk.LabelFrame(self.container, text="Transakcije", padding=10, style="Bold.TLabelframe")
        okvir.grid(row=3, column=0, sticky="nsew")

        okvir.grid_rowconfigure(0, weight=1)
        okvir.grid_columnconfigure(0, weight=1)

        stupci = ("id", "datum", "iznos", "tip", "kategorija", "opis")
        self.tablica = ttk.Treeview(okvir, columns=stupci, show="headings")
        

        for s, naziv, w, a in [
            ("id", "ID", 60, "center"),
            ("datum", "Datum", 110, "center"),
            ("iznos", "Iznos", 110, "e"),
            ("tip", "Tip", 90, "center"),
            ("kategorija", "Kategorija", 140, "w"),
            ("opis", "Opis", 520, "w"),
        ]:
            self.tablica.heading(s, text=naziv)
            self.tablica.column(s, width=w, anchor=a)

        skrol = ttk.Scrollbar(okvir, orient="vertical", command=self.tablica.yview)
        self.tablica.configure(yscrollcommand=skrol.set)

        self.tablica.grid(row=0, column=0, sticky="nsew")
        skrol.grid(row=0, column=1, sticky="ns")

        self.tablica.bind("<<TreeviewSelect>>", self._odabran_red)

    def _odabran_red(self, _event=None):
        odabrano = self.tablica.selection()
        if hasattr(self, "btn_uredi"):
            if odabrano:
                self.btn_uredi.state(["!disabled"])
            else:
                self.btn_uredi.state(["disabled"])
        if hasattr(self, "btn_obrisi"):
            if odabrano:
                self.btn_obrisi.state(["!disabled"])
            else:
                self.btn_obrisi.state(["disabled"])
    
    def _napravi_donju_traku(self):
        traka = ttk.Frame(self.container, padding=(0, 8))
        traka.grid(row=4, column=0, sticky="ew")

        traka.grid_columnconfigure(0, weight=1)

        desno = ttk.Frame(traka)
        desno.grid(row=0, column=0, sticky="e")

        # Uređivanje transakcije gumb 
        self.btn_uredi = ttk.Button(desno, text="Uredi", command=self.uredi_odabranu)
        self.btn_uredi.state(["disabled"])
        self.btn_uredi.pack(side="left", padx=(0, 8))

        # Brisanje transakcije gumb
        self.btn_obrisi = ttk.Button(
            desno,
            text="Obriši",
            command=self.obrisi_odabranu
        )
        self.btn_obrisi.state(["disabled"])
        self.btn_obrisi.pack(side="left", padx=(0, 8))

        # Izlazak iz uređivanja ili dodavanja transakcije 
        self.btn_odustani = ttk.Button(desno, text="Odustani", command=self.izadi_iz_uredivanja)
        self.btn_odustani.state(["disabled"])
        self.btn_odustani.pack(side="left")
    

    def uredi_odabranu(self):
        odabrano = self.tablica.selection()
        if not odabrano:
            messagebox.showerror("Greška", "Odaberi transakciju iz tablice.")
            return

        # Forma se puni iz odabranog retka 
        self.ucitaj_u_formu()

        # uđi u mode uređivanja
        if hasattr(self, "btn_dodaj"):
            self.btn_dodaj.state(["disabled"])
        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["!disabled"])
        if hasattr(self, "btn_odustani"):
            self.btn_odustani.state(["!disabled"])
        if hasattr(self, "okvir_unos"):
            self.okvir_unos.configure(text="Ažuriranje transakcije")


    def izadi_iz_uredivanja(self):
        # 1) očisti unos (radi i za "dodaj" i za "uredi")
        self.resetiraj_formu()

        # 2) makni selekciju u tablici (ako je ima)
        try:
            self.tablica.selection_remove(self.tablica.selection())
        except Exception:
            pass

        # 3) gumbi u normalu
        if hasattr(self, "btn_dodaj"):
            self.btn_dodaj.state(["!disabled"])
        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["disabled"])
        if hasattr(self, "btn_uredi"):
            self.btn_uredi.state(["disabled"])
        if hasattr(self, "btn_odustani"):
            self.btn_odustani.state(["disabled"])
        if hasattr(self, "okvir_unos"):
            self.okvir_unos.configure(text="Unos transakcije")

        if hasattr(self, "btn_obrisi"):
            self.btn_obrisi.state(["disabled"])


    def _omoguci_odustani(self, *_):
        if hasattr(self, "btn_odustani"):
            self.btn_odustani.state(["!disabled"])
   

    def osvjezi_tablicu(self):
        for stavka in self.tablica.get_children():
            self.tablica.delete(stavka)

        godina = self.godina_var.get()
        mjesec = self.mjesec_var.get()

        transakcije = dohvati_transakcije_za_mjesec(godina, mjesec)

        odabrana_kategorija = self.filtr_kategorija_var.get()
        if odabrana_kategorija != "Sve":
            transakcije = [
                t for t in transakcije
                if str(t["kategorija"]).strip().lower() == odabrana_kategorija.strip().lower()
            ]

        for t in transakcije:
            iznos = float(t["iznos"])

            if str(t["tip"]).lower() == "rashod":
                iznos_txt = f"-{iznos:.2f} €"
            else:
                iznos_txt = f"+{iznos:.2f} €"

            self.tablica.insert("", "end", values=(
                t["id"],
                t["datum"],
                iznos_txt,
                t["tip"],
                t["kategorija"],
                t.get("opis", "")
    ))


    def spremi_transakciju(self):
        datum = self.datum_var.get().strip()
        iznos_txt = self.iznos_var.get().strip()
        tip = self.tip_var.get().strip()
        kategorija = self.kategorija_var.get().strip()
        opis = self.opis_var.get().strip()

        if not datum or not iznos_txt or not kategorija:
            messagebox.showerror("Greška", "Popuni: datum, iznos i kategorija.")
            return

        try:
            iznos = float(iznos_txt.replace(",", "."))
            if iznos < 0:
                messagebox.showerror("Greška", "Iznos mora biti >= 0.")
                return
        except ValueError:
            messagebox.showerror("Greška", "Iznos mora biti broj.")
            return

        dodaj_transakciju(datum, iznos, tip, kategorija, opis)

        self.resetiraj_formu()
        self.osvjezi_tablicu()
        self._toast("Dodano", "check")

    def ucitaj_excel(self):
        putanja = filedialog.askopenfilename(
            title="Odaberi PBZ Excel",
            filetypes=[("Excel datoteke", "*.xlsx *.xls"), ("Sve datoteke", "*.*")]
        )
        if not putanja:
            return

        try:
            transakcije = procitaj_excel_transakcije(putanja)
            upisano = dodaj_vise_transakcija(transakcije)
            messagebox.showinfo("Uvoz", f"Uvezeno: {upisano} transakcija.")
            self.osvjezi_tablicu()
        except Exception as e:
            messagebox.showerror("Greška", str(e))

    def ucitaj_u_formu(self, _event=None):
        odabrano = self.tablica.selection()
        if not odabrano:
            return

        item = self.tablica.item(odabrano[0])
        vrijednosti = item.get("values", [])
        if not vrijednosti:
            return

        self.uredjivanje_id = int(vrijednosti[0])
        self.datum_var.set(str(vrijednosti[1]))

        iznos_txt = str(vrijednosti[2]).replace("€", "").strip().replace(",", ".")
        # makni + i pretvori - u pozitivno (iznos u formi je uvijek pozitivan)
        iznos_txt = iznos_txt.replace("+", "").strip()
        if iznos_txt.startswith("-"):
            iznos_txt = iznos_txt[1:].strip()
        self.iznos_var.set(iznos_txt)

        self.tip_var.set(str(vrijednosti[3]))
        self.kategorija_var.set(str(vrijednosti[4]))
        self.opis_var.set(str(vrijednosti[5]))

        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["!disabled"])

        if hasattr(self, "btn_dodaj"):
            self.btn_dodaj.state(["disabled"])
        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["!disabled"])

    def azuriraj_odabranu(self):
        if self.uredjivanje_id is None:
            messagebox.showerror("Greška", "Odaberi transakciju iz tablice.")
            return

        datum = self.datum_var.get().strip()
        iznos_txt = self.iznos_var.get().strip()
        tip = self.tip_var.get().strip()
        kategorija = self.kategorija_var.get().strip()
        opis = self.opis_var.get().strip()

        if not datum or not iznos_txt or not kategorija:
            messagebox.showerror("Greška", "Popuni: datum, iznos i kategorija.")
            return

        try:
            iznos = float(iznos_txt.replace(",", "."))
            if iznos < 0:
                messagebox.showerror("Greška", "Iznos mora biti >= 0.")
                return
        except ValueError:
            messagebox.showerror("Greška", "Iznos mora biti broj.")
            return

        azuriraj_transakciju(self.uredjivanje_id, datum, iznos, tip, kategorija, opis)

        self.izadi_iz_uredivanja()
        self.osvjezi_tablicu()
        self._toast("Ažurirano", "edit")

    def resetiraj_formu(self):
        self.uredjivanje_id = None
        self.iznos_var.set("")
        self.kategorija_var.set("Hrana")
        self.opis_var.set("")
        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["disabled"])
        if hasattr(self, "btn_dodaj"):
            self.btn_dodaj.state(["!disabled"])
        if hasattr(self, "btn_azuriraj"):
            self.btn_azuriraj.state(["disabled"])
        if hasattr(self, "btn_odustani"):
            self.btn_odustani.state(["disabled"])
        if hasattr(self, "btn_obrisi"):
            self.btn_obrisi.state(["disabled"])

    def obrisi_odabranu(self):
        odabrano = self.tablica.selection()
        if not odabrano:
            messagebox.showerror("Greška", "Nije odabrana nijedna transakcija.")
            return

        item = self.tablica.item(odabrano[0])
        id_transakcije = item["values"][0]

        if not messagebox.askyesno("Potvrda", "Jeste li sigurni da želite obrisati transakciju?"):
            return

        obrisi_transakciju(int(id_transakcije))
        self.resetiraj_formu()
        self.osvjezi_tablicu()

    def obrisi_sve(self):
        if not messagebox.askyesno("Potvrda", "Jeste li sigurni da želite obrisati sve transakcije?"):
            return

        obrisi_sve_transakcije()
        self.resetiraj_formu()
        self.osvjezi_tablicu()
        

    # TOAST PORUKE KADA JE NEKA TRANAKCIJA DODANA ILI OBRISANA 
    def _toast(self, poruka: str, ikona_key: str | None = None, ms: int = 1800):
        # ugasi stari toast
        if getattr(self, "_toast_win", None) is not None:
            try:
                self._toast_win.destroy()
            except Exception:
                pass
            self._toast_win = None

        win = tk.Toplevel(self)
        self._toast_win = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)

        # izgled (da se vidi)
        bg = "#222222"
        fg = "#ffffff"

        outer = tk.Frame(win, bg=bg, bd=0, highlightthickness=0)
        outer.pack(fill="both", expand=True)

        inner = tk.Frame(outer, bg=bg)
        inner.pack(padx=18, pady=12)

        # ikona + tekst
        icon = None
        if ikona_key and hasattr(self, "ikone"):
            icon = self.ikone.get(ikona_key)

        if icon is not None:
            tk.Label(inner, image=icon, bg=bg).pack(side="left", padx=(0, 10))

        tk.Label(inner, text=poruka, bg=bg, fg=fg, font=("Segoe UI", 11, "bold"))\
            .pack(side="left")

        win.update_idletasks()
        self.update_idletasks()

        # centriraj na sredinu glavnog prozora
        root_x = self.winfo_rootx()
        root_y = self.winfo_rooty()
        root_w = self.winfo_width()
        root_h = self.winfo_height()

        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()

        x = root_x + (root_w - w) // 2
        y = root_y + (root_h - h) // 2

        win.geometry(f"{w}x{h}+{x}+{y}")

        def close_toast():
            if getattr(self, "_toast_win", None) is win:
                try:
                    win.destroy()
                except Exception:
                    pass
                self._toast_win = None

        win.after(ms, close_toast)



    # ---------------- GRAFOVI (poziv iz grafovi.py) ----------------

    def prikazi_graf_potrosnje(self):
        godina = self.godina_var.get()
        mjesec = self.mjesec_var.get()
        transakcije = dohvati_transakcije_za_mjesec(godina, mjesec)
        prikazi_graf_potrosnje_prozor(self, godina, mjesec, transakcije)

    def prikazi_graf_prihod_rashod(self):
        godina = self.godina_var.get()
        podaci = dohvati_prihod_rashod_po_mjesecima(godina)
        prikazi_graf_prihod_rashod_prozor(self, godina, podaci)

    def _centriraj_prozor_windows(self, sirina: int, visina: int):
        import ctypes

        # Dohvati "work area" (bez taskbara)
        SPI_GETWORKAREA = 0x0030
        rect = ctypes.wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)

        work_sirina = rect.right - rect.left
        work_visina = rect.bottom - rect.top

        x = rect.left + (work_sirina - sirina) // 2
        y = rect.top + (work_visina - visina) // 2

        self.geometry(f"{sirina}x{visina}+{x}+{y}")