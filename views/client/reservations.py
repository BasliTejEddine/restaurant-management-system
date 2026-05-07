import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import ReservationModel, ClientInviteModel

class ClientReservationsView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self.selected_id = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="📅 Mes Réservations",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(pady=15, padx=20, anchor="w")
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(btn_frame, text="➕ Nouvelle réservation",
                      fg_color=COLORS["success"], **BTN_STYLE, command=self._nouvelle_reservation).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="❌ Annuler",
                      fg_color=COLORS["danger"], **BTN_STYLE, command=self._annuler_reservation).pack(side="left", padx=3)
        
        self.tree = make_table(self, ["ID", "Date", "Personnes", "Table", "Statut", "⭐"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
    
    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None
    
    def refresh(self):
        clear_tree(self.tree)
        reservations = ClientInviteModel.get_client_reservations(self.client_id)
        for r in reservations:
            rating = "⭐" * r.get("rating", 0) if r.get("rating", 0) > 0 else "—"
            self.tree.insert("", "end", iid=r["id"],
                             values=(r["id"], str(r["date_reservation"])[:16],
                                     r["nb_personnes"], r["table_numero"] or "—", r["statut"], rating))
    
    def _nouvelle_reservation(self):
        m = Modal(self, "Nouvelle Réservation", height=500)
        date_e = m.field("Date & Heure (YYYY-MM-DD HH:MM)", 0)
        date_e.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        nb_e = m.field("Nombre de personnes", 1)
        nb_e.insert(0, "2")
        table_e = m.field("Numéro de table souhaité", 2)
        table_e.insert(0, "1")
        notes_e = m.field("Notes / demandes spéciales", 3)
        
        def save():
            try:
                ReservationModel.add(self.client_id, date_e.get(), int(nb_e.get()), int(table_e.get()), notes_e.get())
                self.refresh()
                m.destroy()
                messagebox.showinfo("✅", "Réservation envoyée ! Elle sera confirmée par notre équipe.")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="💾 Envoyer", fg_color=COLORS["success"], command=save).pack(pady=15)
    
    def _annuler_reservation(self):
        if not self.selected_id:
            messagebox.showwarning("Attention", "Sélectionnez une réservation")
            return
        if messagebox.askyesno("Confirmation", "Annuler cette réservation ?"):
            ReservationModel.update_statut(self.selected_id, "annulee")
            self.refresh()
            messagebox.showinfo("✅", "Réservation annulée")