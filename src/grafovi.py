import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import ctypes

def _centriraj_toplevel(prozor: tk.Toplevel, sirina: int, visina: int):
    prozor.update_idletasks()

    # Windows "work area" (bez taskbara)
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)

    work_w = rect.right - rect.left
    work_h = rect.bottom - rect.top

    x = rect.left + (work_w - sirina) // 2
    y = rect.top + (work_h - visina) // 2

    prozor.geometry(f"{sirina}x{visina}+{x}+{y}")


def prikazi_graf_potrosnje(master, godina: int, mjesec: int, transakcije: list[dict]):
    rashodi = [t for t in transakcije if str(t["tip"]).strip().lower() == "rashod"]

    if not rashodi:
        from tkinter import messagebox
        messagebox.showinfo("Graf", "Nema rashoda u odabranom mjesecu.")
        return

    po_kategoriji = {}
    for t in rashodi:
        kat = str(t["kategorija"]).strip()
        iznos = float(t["iznos"])
        po_kategoriji[kat] = po_kategoriji.get(kat, 0.0) + iznos

    kategorije = list(po_kategoriji.keys())
    iznosi = [po_kategoriji[k] for k in kategorije]

    prozor = tk.Toplevel(master)
    prozor.title(f"Potrošnja po kategorijama — {godina}-{mjesec:02d}")
    _centriraj_toplevel(prozor, 900, 500)

    fig = Figure(figsize=(9, 4.5))
    ax = fig.add_subplot(111)

    stupci = ax.bar(kategorije, iznosi)

    for stupac in stupci:
        v = stupac.get_height()
        ax.text(
            stupac.get_x() + stupac.get_width() / 2,
            v,
            f"{v:.2f} €",
            ha="center",
            va="bottom",
            fontsize=9
        )

    ax.set_title("Potrošnja po kategorijama (rashodi)")
    ax.set_xlabel("Kategorija")
    ax.set_ylabel("€")
    ax.tick_params(axis="x", rotation=35)

    fig.tight_layout()

    platno = FigureCanvasTkAgg(fig, master=prozor)
    platno.draw()
    platno.get_tk_widget().pack(fill="both", expand=True)


def prikazi_graf_prihod_rashod(master, godina: int, podaci_po_mjesecima: list[dict]):
    prihodi = [0.0] * 12
    rashodi = [0.0] * 12

    for r in podaci_po_mjesecima:
        m = int(r["mjesec"])
        if 1 <= m <= 12:
            prihodi[m - 1] = float(r["prihod"] or 0)
            rashodi[m - 1] = float(r["rashod"] or 0)

    prozor = tk.Toplevel(master)
    prozor.title(f"Prihodi vs rashodi — {godina}")
    _centriraj_toplevel(prozor, 950, 520)

    fig = Figure(figsize=(9.5, 4.7))
    ax = fig.add_subplot(111)

    x = list(range(1, 13))
    sirina = 0.4

    x_prihod = [i - sirina / 2 for i in x]
    x_rashod = [i + sirina / 2 for i in x]

    stupci_prihod = ax.bar(x_prihod, prihodi, width=sirina, label="Prihod")
    stupci_rashod = ax.bar(x_rashod, rashodi, width=sirina, label="Rashod")

    for stupac in stupci_prihod:
        v = stupac.get_height()
        if v > 0:
            ax.text(stupac.get_x() + stupac.get_width()/2, v, f"{v:.0f} €", ha="center", va="bottom", fontsize=8)

    for stupac in stupci_rashod:
        v = stupac.get_height()
        if v > 0:
            ax.text(stupac.get_x() + stupac.get_width()/2, v, f"{v:.0f} €", ha="center", va="bottom", fontsize=8)

    ax.set_title("Prihodi i rashodi po mjesecima")
    ax.set_xlabel("Mjesec")
    ax.set_ylabel("€")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{m:02d}" for m in range(1, 13)])
    ax.legend()

    fig.tight_layout()

    platno = FigureCanvasTkAgg(fig, master=prozor)
    platno.draw()
    platno.get_tk_widget().pack(fill="both", expand=True)
