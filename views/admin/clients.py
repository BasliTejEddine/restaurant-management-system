import customtkinter as ctk
from tkinter import messagebox, filedialog
import csv
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import ClientModel

class ClientsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(bar, text="👤 Gestion des Clients",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(side="left")
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(bar, placeholder_text="🔍 Rechercher...",
                     width=200, textvariable=self.search_var).pack(side="right")
        self.search_var.trace_add("write", lambda *_: self.refresh())

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="➕ Ajouter",   fg_color=COLORS["success"], **BTN_STYLE, command=self.open_add).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="✏️ Modifier",  fg_color=COLORS["accent2"], **BTN_STYLE, command=self.open_edit).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🗑️ Supprimer", fg_color=COLORS["danger"],  **BTN_STYLE, command=self.delete).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📁 Export CSV", fg_color=COLORS["purple"], **BTN_STYLE, command=self.export_csv).pack(side="right", padx=3)

        self.tree = make_table(self, ["ID","Nom","Prénom","Téléphone","Email"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for c in ClientModel.get_all(self.search_var.get()):
            self.tree.insert("", "end", iid=c["id"],
                             values=(c["id"], c["nom"], c["prenom"],
                                     c["telephone"] or "", c["email"] or ""))

    def _modal_form(self, title, data=None):
        m = Modal(self, title, height=520)
        nom    = m.field("Nom",       0); data and nom.insert(0, data["nom"])
        prenom = m.field("Prénom",    1); data and prenom.insert(0, data["prenom"])
        tel    = m.field("Téléphone", 2); data and tel.insert(0, data["telephone"] or "")
        email  = m.field("Email",     3); data and email.insert(0, data["email"] or "")
        adr    = m.field("Adresse",   4); data and adr.insert(0, data["adresse"] or "")
        return m, nom, prenom, tel, email, adr

    def open_add(self):
        m, nom, prenom, tel, email, adr = self._modal_form("Ajouter un Client")
        def save():
            try:
                ClientModel.add(nom.get(), prenom.get(), tel.get(), email.get(), adr.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def open_edit(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne un client d'abord.")
            return
        data = next(c for c in ClientModel.get_all() if c["id"] == self.selected_id)
        m, nom, prenom, tel, email, adr = self._modal_form("Modifier Client", data)
        def save():
            try:
                ClientModel.update(self.selected_id, nom.get(), prenom.get(),
                                   tel.get(), email.get(), adr.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne un client d'abord.")
            return
        if messagebox.askyesno("Confirmation", "Supprimer ce client ?"):
            ClientModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ID","Nom","Prénom","Téléphone","Email","Adresse"])
                for c in ClientModel.get_all():
                    writer.writerow([c["id"],c["nom"],c["prenom"],c["telephone"],c["email"],c["adresse"]])
            messagebox.showinfo("Export", "CSV exporté !")