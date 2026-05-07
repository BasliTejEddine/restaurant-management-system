import customtkinter as ctk
from config import COLORS
from utils import make_table
from models import StatsModel

class DashboardView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="🍽️  Tableau de Bord",
                     font=("Segoe UI", 22, "bold"),
                     text_color=COLORS["accent"]).pack(pady=(15, 10))

        stats = StatsModel.get_dashboard()

        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.pack(fill="x", padx=20, pady=10)

        kpis = [
            ("👥 Clients",            stats["clients"],                        COLORS["accent2"]),
            ("📋 Commandes actives",  stats["commandes_en_cours"],             COLORS["accent"]),
            ("💰 Chiffre d'affaires", f'{stats["chiffre_affaires"]:.2f} DT',  COLORS["success"]),
            ("📅 Réservations",       stats["reservations_en_attente"],        COLORS["warning"]),
            ("👨‍🍳 Employés",           stats["employes"],                       COLORS["purple"]),
        ]
        for i, (label, value, color) in enumerate(kpis):
            card = ctk.CTkFrame(kpi_frame, fg_color=color,
                                corner_radius=12, width=160, height=90)
            card.grid(row=0, column=i, padx=8, pady=5, sticky="nsew")
            card.grid_propagate(False)
            ctk.CTkLabel(card, text=str(value),
                         font=("Segoe UI", 24, "bold"),
                         text_color="white").place(relx=0.5, rely=0.4, anchor="center")
            ctk.CTkLabel(card, text=label,
                         font=("Segoe UI", 10),
                         text_color="white").place(relx=0.5, rely=0.78, anchor="center")
        for i in range(5):
            kpi_frame.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(self, text="🏆 Top 5 Plats les plus commandés",
                     font=("Segoe UI", 15, "bold")).pack(pady=(20, 5))
        tree = make_table(self, ["Plat", "Quantité vendue"])
        for row in stats["top_plats"]:
            tree.insert("", "end", values=(row["nom"], row["vendu"]))