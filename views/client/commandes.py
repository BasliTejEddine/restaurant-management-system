import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import PlatModel, CommandeModel, ClientInviteModel

class ClientCommandesView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="🧾 Mes Commandes",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(pady=15, padx=20, anchor="w")
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(btn_frame, text="🛒 Nouvelle commande",
                      fg_color=COLORS["success"], **BTN_STYLE, command=self._nouvelle_commande).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📋 Voir détails",
                      fg_color=COLORS["accent2"], **BTN_STYLE, command=self._voir_details).pack(side="left", padx=3)
        
        self.tree = make_table(self, ["ID", "Date", "Total (DT)", "Statut", "Payé"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
    
    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None
    
    def refresh(self):
        clear_tree(self.tree)
        commandes = ClientInviteModel.get_client_orders(self.client_id)
        for c in commandes:
            paye = "✅" if c.get("est_paye", 0) > 0 else "❌"
            self.tree.insert("", "end", iid=c["id"],
                             values=(c["id"], str(c["date_commande"])[:16],
                                     f'{c["total"]:.2f}', c["statut"], paye))
    
    def _nouvelle_commande(self):
        m = Modal(self, "Nouvelle Commande", height=500, width=500)
        
        plats = [p for p in PlatModel.get_all() if p["disponible"]]
        if not plats:
            messagebox.showwarning("Attention", "Aucun plat disponible")
            m.destroy()
            return
        
        plat_map = {f'{p["nom"]} – {p["prix"]:.2f} DT': p for p in plats}
        plat_cb = m.field("Plat", 0, values=list(plat_map.keys()))
        plat_cb.set(list(plat_map.keys())[0])
        
        qte_e = m.field("Quantité", 1)
        qte_e.insert(0, "1")
        
        def commander():
            try:
                p = plat_map.get(plat_cb.get())
                if not p:
                    return
                qte = int(qte_e.get())
                if qte <= 0:
                    messagebox.showerror("Erreur", "Quantité invalide")
                    return
                cmd_id = CommandeModel.create(self.client_id)
                CommandeModel.add_ligne(cmd_id, p["id"], qte, p["prix"])
                messagebox.showinfo("✅", f"Commande #{cmd_id} passée avec succès !")
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="✅ Commander", fg_color=COLORS["success"], command=commander).pack(pady=15)
    
    def _voir_details(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande")
            return
        lignes = CommandeModel.get_lignes(self.selected_id)
        m = Modal(self, f"Détails Commande #{self.selected_id}", height=400, width=500)
        tree = make_table(m, ["Plat", "Qté", "Prix unit.", "Sous-total"])
        total = 0
        for l in lignes:
            st = l["quantite"] * l["prix_unitaire"]
            total += st
            tree.insert("", "end", values=(l["plat_nom"], l["quantite"], f'{l["prix_unitaire"]:.2f}', f'{st:.2f}'))
        ctk.CTkLabel(m, text=f"TOTAL: {total:.2f} DT", font=("Segoe UI", 14, "bold"), text_color=COLORS["accent"]).pack(pady=10)