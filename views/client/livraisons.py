import customtkinter as ctk
from config import COLORS
from components.table import make_table, clear_tree
from models import ClientInviteModel

class ClientLivraisonsView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="📦 Mes Livraisons",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(pady=15, padx=20, anchor="w")
        self.tree = make_table(self, ["Commande", "Adresse", "Livreur", "Statut", "Total (DT)"])
    
    def refresh(self):
        clear_tree(self.tree)
        livraisons = ClientInviteModel.get_client_deliveries(self.client_id)
        for l in livraisons:
            self.tree.insert("", "end", values=(
                f"#{l['commande_id']}", l["adresse"][:40],
                l.get("livreur_nom", "—") or "—", l["statut"], f'{l["total"]:.2f}'
            ))