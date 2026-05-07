import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import ReservationModel

class ReservationsView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="📅 Gestion des Réservations (Consultation)",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")
        
        filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        filter_frame.pack(fill="x", padx=15, pady=8)
        
        ctk.CTkLabel(filter_frame, text="Table:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        self.table_var = ctk.StringVar(value="all")
        table_combo = ctk.CTkComboBox(filter_frame, values=["all","1","2","3","4","5","6","7","8","9","10"],
                                       variable=self.table_var, width=100, height=32)
        table_combo.pack(side="left", padx=5)
        self.table_var.trace_add("write", lambda *_: self.refresh())
        
        ctk.CTkLabel(filter_frame, text="Personnes:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        self.nb_var = ctk.StringVar(value="all")
        nb_combo = ctk.CTkComboBox(filter_frame, values=["all","1","2","3","4","5","6","8","10","12"],
                                    variable=self.nb_var, width=100, height=32)
        nb_combo.pack(side="left", padx=5)
        self.nb_var.trace_add("write", lambda *_: self.refresh())
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkButton(btn_frame, text="🔄 Changer statut",       fg_color=COLORS["warning"], **BTN_STYLE, command=self.change_statut).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🗑️ Supprimer",            fg_color=COLORS["danger"],  **BTN_STYLE, command=self.delete).pack(side="left", padx=3)
        
        ctk.CTkLabel(btn_frame, text="🔍 Consultation uniquement - Pas d'ajout de réservation ou de note",
                     font=("Segoe UI", 11), text_color=COLORS["warning"]).pack(side="right", padx=10)
        
        self.tree = make_table(self, ["ID","Client","Date & Heure","Personnes","Table","Statut","⭐"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.tree)
        reservations = ReservationModel.get_all()
        
        table_filter = self.table_var.get()
        if table_filter != "all":
            reservations = [r for r in reservations if r.get("table_numero") == int(table_filter)]
        
        nb_filter = self.nb_var.get()
        if nb_filter != "all":
            reservations = [r for r in reservations if r["nb_personnes"] == int(nb_filter)]
        
        for r in reservations:
            rating = "⭐" * r.get("rating", 0) if r.get("rating", 0) > 0 else "—"
            self.tree.insert("", "end", iid=r["id"],
                             values=(r["id"], r["client_nom"],
                                     str(r["date_reservation"])[:16],
                                     r["nb_personnes"], r["table_numero"] or "—", r["statut"], rating))

    def change_statut(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une réservation.")
            return
        m = Modal(self, "Changer le Statut", height=240)
        s = m.field("Nouveau statut", 0, values=["en_attente","confirmee","annulee"])
        s.set("confirmee")
        def save():
            ReservationModel.update_statut(self.selected_id, s.get())
            self.refresh()
            m.destroy()
        ctk.CTkButton(m, text="💾 Confirmer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une réservation.")
            return
        if messagebox.askyesno("Confirmation","Supprimer cette réservation ?"):
            ReservationModel.delete(self.selected_id)
            self.selected_id = None
            self.refresh()