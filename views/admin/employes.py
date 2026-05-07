import customtkinter as ctk
from tkinter import messagebox, filedialog
import csv
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import EmployeModel

class EmployesView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(bar, text="👨‍🍳 Gestion des Employés",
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

        self.tree = make_table(self, ["ID","Nom","Prénom","Rôle","Salaire (DT)","Téléphone","Disponible"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        for e in EmployeModel.get_all(self.search_var.get()):
            dispo = "✅" if e.get("disponible",1) else "❌"
            self.tree.insert("", "end", iid=e["id"],
                             values=(e["id"], e["nom"], e["prenom"], e["role"],
                                     f'{e["salaire"]:.2f}', e["telephone"] or "", dispo))

    def _modal_form(self, title, data=None):
        m = Modal(self, title, height=500)
        nom     = m.field("Nom",       0); data and nom.insert(0, data["nom"])
        prenom  = m.field("Prénom",    1); data and prenom.insert(0, data["prenom"])
        role    = m.field("Rôle",      2, values=["serveur","chef","livreur","manager","caissier"])
        data and role.set(data["role"])
        salaire = m.field("Salaire",   3); data and salaire.insert(0, str(data["salaire"]))
        tel     = m.field("Téléphone", 4); data and tel.insert(0, data["telephone"] or "")
        return m, nom, prenom, role, salaire, tel

    def open_add(self):
        m, nom, prenom, role, salaire, tel = self._modal_form("Ajouter Employé")
        def save():
            try:
                EmployeModel.add(nom.get(), prenom.get(), role.get(), float(salaire.get()), tel.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def open_edit(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne un employé.")
            return
        data = next(e for e in EmployeModel.get_all() if e["id"] == self.selected_id)
        m, nom, prenom, role, salaire, tel = self._modal_form("Modifier Employé", data)
        def save():
            try:
                EmployeModel.update(self.selected_id, nom.get(), prenom.get(),
                                    role.get(), float(salaire.get()), tel.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne un employé.")
            return
        if messagebox.askyesno("Confirmation","Supprimer cet employé ?"):
            EmployeModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ID","Nom","Prénom","Rôle","Salaire","Téléphone"])
                for e in EmployeModel.get_all():
                    writer.writerow([e["id"],e["nom"],e["prenom"],e["role"],e["salaire"],e["telephone"]])
            messagebox.showinfo("Export", "Export réussi !")