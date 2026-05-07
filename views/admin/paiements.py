import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import PaiementModel

class PaiementsView(ctk.CTkFrame):
    def __init__(self, parent, readonly=False):
        super().__init__(parent, fg_color="transparent")
        self.readonly = readonly
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="💳 Gestion des Paiements" + (" (Consultation)" if self.readonly else ""),
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        
        if not self.readonly:
            ctk.CTkButton(btn_frame, text="➕ Enregistrer paiement",
                          fg_color=COLORS["success"], **BTN_STYLE, command=self.open_add).pack(side="left", padx=3)
        else:
            ctk.CTkLabel(btn_frame, text="🔍 Mode Consultation - Ajout désactivé",
                         font=("Segoe UI", 11), text_color=COLORS["warning"]).pack(side="left", padx=10)
        
        self.tree = make_table(self, ["ID","Client","Commande #","Montant (DT)","Mode","Date"])

    def refresh(self):
        clear_tree(self.tree)
        for p in PaiementModel.get_all():
            self.tree.insert("", "end", iid=p["id"],
                             values=(p["id"], p["client_nom"], p["commande_id"],
                                     f'{p["montant"]:.2f}', p["mode"],
                                     str(p["date_paiement"])[:16]))

    def open_add(self):
        if self.readonly:
            messagebox.showwarning("Attention", "Mode consultation - vous ne pouvez pas ajouter de paiement")
            return
        commandes = PaiementModel.get_unpaid_commandes()
        if not commandes:
            messagebox.showinfo("Info","Toutes les commandes sont payées.")
            return
        m = Modal(self, "Enregistrer un Paiement", height=360)
        cmd_map = {f'#{c["id"]} – {c["client_nom"]} ({c["total"]:.2f}DT)': c for c in commandes}
        cb = m.field("Commande", 0, values=list(cmd_map.keys()))
        cb.set(list(cmd_map.keys())[0])
        montant = m.field("Montant (DT)", 1)
        def on_select(_=None):
            c = cmd_map.get(cb.get())
            if c:
                montant.delete(0,"end")
                montant.insert(0, str(c["total"]))
        cb.bind("<<ComboboxSelected>>", on_select)
        on_select()
        mode = m.field("Mode", 2, values=["cash","carte","virement"])
        mode.set("cash")
        def save():
            c = cmd_map.get(cb.get())
            try:
                PaiementModel.add(c["id"], float(montant.get()), mode.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)