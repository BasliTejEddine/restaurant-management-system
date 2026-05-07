import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from models import PlatModel

class ChefCuisineView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="👨‍🍳 Espace Chef – Gestion Cuisine",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")

        info = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=10)
        info.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(info, text="Marquez les plats en préparation ou disponibles selon l'état réel de la cuisine.",
                     font=("Segoe UI", 11), text_color="#ccc", wraplength=700
                     ).pack(padx=15, pady=8)

        prep_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=10)
        prep_frame.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(prep_frame, text="🍳 PLATS EN PRÉPARATION",
                     font=("Segoe UI", 13, "bold"), text_color=COLORS["warning"]).pack(pady=10)
        self.prep_tree = make_table(prep_frame, ["ID","Nom","Catégorie","Prix (DT)"])

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="🍳 Marquer En préparation", fg_color=COLORS["warning"], **BTN_STYLE,
                      command=lambda: self._set_prep(1)).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="✅ Marquer Disponible",      fg_color=COLORS["success"], **BTN_STYLE,
                      command=lambda: self._set_prep(0)).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🔄 Actualiser", fg_color=COLORS["accent2"], **BTN_STYLE,
                      command=self.refresh).pack(side="right", padx=3)

        ctk.CTkLabel(self, text="📋 TOUS LES PLATS",
                     font=("Segoe UI", 13, "bold"), text_color=COLORS["accent"]).pack(pady=(20,5), padx=15, anchor="w")
        self.tree = make_table(self, ["ID","Nom","Catégorie","Prix (DT)","Disponible","En préparation"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        clear_tree(self.prep_tree)
        
        for p in PlatModel.get_all():
            dispo = "✅" if p["disponible"] else "❌"
            prep  = "🍳 En cours" if p.get("en_preparation") else "—"
            self.tree.insert("", "end", iid=p["id"],
                             values=(p["id"], p["nom"], p["categorie"],
                                     f'{p["prix"]:.2f}', dispo, prep))
            
            if p.get("en_preparation"):
                self.prep_tree.insert("", "end", iid=f"prep_{p['id']}",
                                     values=(p["id"], p["nom"], p["categorie"], f'{p["prix"]:.2f}'))

    def _set_prep(self, val):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne un plat d'abord.")
            return
        PlatModel.set_preparation(self.selected_id, val)
        action = "en préparation" if val else "disponible"
        messagebox.showinfo("✅", f"Plat marqué comme {action}.")
        self.refresh()