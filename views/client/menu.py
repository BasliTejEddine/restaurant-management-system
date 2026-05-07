import customtkinter as ctk
from tkinter import messagebox
from config import COLORS
from components.modal import Modal
from models import PlatModel, CommandeModel

class ClientMenuView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=12)
        header.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(header, text="🍽️  Notre Menu",
                     font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=12)

        plats = PlatModel.get_all()
        categories = {
            "entree": "🥗 Entrées",
            "plat_principal": "🍽️ Plats Principaux",
            "dessert": "🍰 Desserts",
            "boisson": "🥤 Boissons"
        }
        
        for cat_key, cat_name in categories.items():
            cat_plats = [p for p in plats if p["categorie"] == cat_key and p["disponible"]]
            if cat_plats:
                cat_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=10)
                cat_frame.pack(fill="x", padx=20, pady=10)
                
                ctk.CTkLabel(cat_frame, text=cat_name,
                             font=("Segoe UI", 16, "bold"), text_color=COLORS["accent"]).pack(pady=10, anchor="w", padx=15)
                
                grid_frame = ctk.CTkFrame(cat_frame, fg_color="transparent")
                grid_frame.pack(padx=15, pady=10)
                
                for i, p in enumerate(cat_plats):
                    row = i // 2
                    col = i % 2
                    
                    plat_card = ctk.CTkFrame(grid_frame, fg_color=COLORS["accent2"], corner_radius=8)
                    plat_card.grid(row=row, column=col, padx=10, pady=5, sticky="nsew")
                    
                    ctk.CTkLabel(plat_card, text=p["nom"],
                                 font=("Segoe UI", 13, "bold")).pack(pady=(10, 0))
                    ctk.CTkLabel(plat_card, text=f"{p['prix']:.2f} DT",
                                 font=("Segoe UI", 12), text_color=COLORS["success"]).pack(pady=5)
                    
                    ctk.CTkButton(plat_card, text="Commander", width=100, height=30,
                                 fg_color=COLORS["accent"],
                                 command=lambda pid=p["id"], pnom=p["nom"], pprix=p["prix"]: self._commander_plat(pid, pnom, pprix)).pack(pady=10)
                
                for i in range(2):
                    grid_frame.grid_columnconfigure(i, weight=1)
    
    def _commander_plat(self, plat_id, plat_nom, plat_prix):
        m = Modal(self, f"Commander {plat_nom}", height=300)
        
        ctk.CTkLabel(m.form, text=f"Plat: {plat_nom}",
                     font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=10)
        ctk.CTkLabel(m.form, text=f"Prix unitaire: {plat_prix:.2f} DT",
                     font=("Segoe UI", 12)).grid(row=1, column=0, sticky="w", pady=5)
        
        ctk.CTkLabel(m.form, text="Quantité:", anchor="w").grid(row=2, column=0, sticky="w", pady=(20, 0))
        qte_e = ctk.CTkEntry(m.form, width=100)
        qte_e.insert(0, "1")
        qte_e.grid(row=3, column=0, sticky="w", pady=5)
        
        def commander():
            try:
                qte = int(qte_e.get())
                if qte <= 0:
                    messagebox.showerror("Erreur", "Quantité invalide")
                    return
                cmd_id = CommandeModel.create(self.client_id)
                CommandeModel.add_ligne(cmd_id, plat_id, qte, plat_prix)
                messagebox.showinfo("✅", f"Commande #{cmd_id} passée avec succès !")
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="✅ Confirmer la commande", width=200,
                      fg_color=COLORS["success"], command=commander).pack(pady=20)