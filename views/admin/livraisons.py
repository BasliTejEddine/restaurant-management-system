import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import LivraisonModel, EmployeModel

class LivraisonsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="🚚 Gestion des Livraisons",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="🔄 Changer statut",      fg_color=COLORS["warning"], **BTN_STYLE, command=self.change_statut).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🔁 Affecter livreur",    fg_color=COLORS["accent2"], **BTN_STYLE, command=self.assign_livreur).pack(side="left", padx=3)

        self.tree = make_table(self, ["ID","Client","Commande #","Livreur","Adresse","Statut"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for l in LivraisonModel.get_all():
            self.tree.insert("", "end", iid=l["id"],
                             values=(l["id"], l["client_nom"], l["commande_id"],
                                     l["livreur_nom"].strip() or "—",
                                     l["adresse"][:30], l["statut"]))

    def change_statut(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une livraison.")
            return
        m = Modal(self, "Changer le Statut", height=240)
        s = m.field("Statut", 0, values=["en_attente","proposee","acceptee","en_cours","livree","rejetee"])
        s.set("en_cours")
        def save():
            LivraisonModel.update_statut(self.selected_id, s.get())
            self.refresh()
            m.destroy()
        ctk.CTkButton(m, text="💾 Confirmer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def assign_livreur(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une livraison.")
            return
        
        livreurs = EmployeModel.get_livreurs_disponibles()
        if not livreurs:
            messagebox.showwarning("Attention","Aucun livreur disponible.")
            return
        
        m = Modal(self, "Affecter un Livreur", height=240)
        liv_map = {f'{l["prenom"]} {l["nom"]}': l["id"] for l in livreurs}
        cb = m.field("Choisir un livreur", 0, values=list(liv_map.keys()))
        cb.set(list(liv_map.keys())[0])
        
        def save():
            try:
                LivraisonModel.assign_livreur(self.selected_id, liv_map[cb.get()])
                LivraisonModel.update_statut(self.selected_id, "proposee")
                self.refresh()
                m.destroy()
                messagebox.showinfo("✅", "Livreur affecté avec succès!")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="✅ Affecter", fg_color=COLORS["success"], command=save).pack(pady=15)