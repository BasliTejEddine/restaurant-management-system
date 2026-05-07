import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import AuthModel

class UtilisateursView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="🔑 Gestion des Utilisateurs",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="➕ Ajouter",   fg_color=COLORS["success"], **BTN_STYLE, command=self.open_add).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🗑️ Supprimer", fg_color=COLORS["danger"],  **BTN_STYLE, command=self.delete).pack(side="left", padx=3)
        self.tree = make_table(self, ["ID", "Nom d'utilisateur", "Rôle"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for u in AuthModel.get_all():
            self.tree.insert("", "end", iid=u["id"],
                             values=(u["id"], u["username"], u["role"]))

    def open_add(self):
        m = Modal(self, "Créer un Compte", height=400)
        username = m.field("Nom d'utilisateur", 0)
        password = m.field("Mot de passe",      1)
        role     = m.field("Rôle", 2, values=["admin","chef","livreur","serveur","client"])
        role.set("serveur")

        def save():
            try:
                AuthModel.add(username.get(), password.get(), role.get(), None)
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Créer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne un utilisateur.")
            return
        if messagebox.askyesno("Confirmation","Supprimer cet utilisateur ?"):
            AuthModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()