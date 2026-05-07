import customtkinter as ctk
from tkinter import messagebox, filedialog
import csv
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import PlatModel

class PlatsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(bar, text="🍔 Gestion des Plats",
                     font=("Segoe UI", 18, "bold"),
                     text_color=COLORS["accent"]).pack(side="left")
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(bar, placeholder_text="🔍 Rechercher par nom...",
                     width=200, textvariable=self.search_var).pack(side="right", padx=5)
        self.search_var.trace_add("write", lambda *_: self.refresh())

        filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        filter_frame.pack(fill="x", padx=15, pady=8)
        ctk.CTkLabel(filter_frame, text="Catégorie:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        self.cat_var = ctk.StringVar(value="all")
        cat_combo = ctk.CTkComboBox(filter_frame, values=["all","entree","plat_principal","dessert","boisson"],
                                     variable=self.cat_var, width=140, height=32)
        cat_combo.pack(side="left", padx=5)
        self.cat_var.trace_add("write", lambda *_: self.refresh())
        
        ctk.CTkLabel(filter_frame, text="Tri:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        self.sort_var = ctk.StringVar(value="nom")
        sort_combo = ctk.CTkComboBox(filter_frame, values=["nom","prix_asc","prix_desc"],
                                      variable=self.sort_var, width=140, height=32)
        sort_combo.pack(side="left", padx=5)
        self.sort_var.trace_add("write", lambda *_: self.refresh())

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="➕ Ajouter",   fg_color=COLORS["success"], **BTN_STYLE, command=self.open_add).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="✏️ Modifier",  fg_color=COLORS["accent2"], **BTN_STYLE, command=self.open_edit).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🗑️ Supprimer", fg_color=COLORS["danger"],  **BTN_STYLE, command=self.delete).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📁 Export CSV", fg_color=COLORS["purple"], **BTN_STYLE, command=self.export_csv).pack(side="right", padx=3)

        self.tree = make_table(self, ["ID", "Nom", "Prix (DT)", "Catégorie", "Disponible"])
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _on_select(self, _=None):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        plats = PlatModel.get_all(self.search_var.get())
        
        cat_filter = self.cat_var.get()
        if cat_filter != "all":
            plats = [p for p in plats if p["categorie"] == cat_filter]
        
        sort_type = self.sort_var.get()
        if sort_type == "prix_asc":
            plats = sorted(plats, key=lambda p: p["prix"])
        elif sort_type == "prix_desc":
            plats = sorted(plats, key=lambda p: p["prix"], reverse=True)
        else:
            plats = sorted(plats, key=lambda p: p["nom"])
        
        for p in plats:
            dispo = "✅" if p["disponible"] else "❌"
            self.tree.insert("", "end", iid=p["id"],
                             values=(p["id"], p["nom"], f'{p["prix"]:.2f}', p["categorie"], dispo))

    def open_add(self):
        m = Modal(self, "Ajouter un Plat")
        nom  = m.field("Nom du plat", 0)
        prix = m.field("Prix (DT)", 1)
        cat  = m.field("Catégorie", 2, values=["entree","plat_principal","dessert","boisson"])
        cat.set("plat_principal")
        def save():
            try:
                PlatModel.add(nom.get(), float(prix.get()), cat.get())
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def open_edit(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne un plat d'abord.")
            return
        row = next(p for p in PlatModel.get_all() if p["id"] == self.selected_id)
        m = Modal(self, "Modifier le Plat")
        nom  = m.field("Nom", 0);       nom.insert(0, row["nom"])
        prix = m.field("Prix (DT)", 1); prix.insert(0, str(row["prix"]))
        cat  = m.field("Catégorie", 2, values=["entree","plat_principal","dessert","boisson"])
        cat.set(row["categorie"])
        dispo = ctk.CTkCheckBox(m.form, text="Disponible")
        dispo.grid(row=7, column=0, sticky="w", pady=8)
        if row["disponible"]:
            dispo.select()
        def save():
            try:
                PlatModel.update(self.selected_id, nom.get(), float(prix.get()),
                                 cat.get(), 1 if dispo.get() else 0)
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionne un plat d'abord.")
            return
        if messagebox.askyesno("Confirmation", "Supprimer ce plat ?"):
            PlatModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["ID","Nom","Prix","Catégorie","Disponible"])
                for p in PlatModel.get_all():
                    writer.writerow([p["id"], p["nom"], p["prix"], p["categorie"], p["disponible"]])
            messagebox.showinfo("Export", "CSV exporté !")