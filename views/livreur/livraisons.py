import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from models import LivraisonModel, EmployeModel
from database import get_connection

class LivreurLivraisonsView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.employe_id = self._get_livreur_id(user)
        self.selected_id = None
        self._build()
        self.refresh()

    def _get_livreur_id(self, user):
        """Récupère l'ID de l'employé livreur à partir des informations utilisateur"""
        username = user.get("username", "")
        password = user.get("password", "")
        
        try:
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            
            # Méthode 1: Chercher par nom d'utilisateur (format prenom.nom)
            parts = username.split('.')
            if len(parts) >= 2:
                prenom = parts[0]
                nom = parts[1]
                cur.execute("""
                    SELECT id FROM employes 
                    WHERE role = 'livreur' 
                    AND LOWER(prenom) = LOWER(%s) 
                    AND LOWER(nom) = LOWER(%s)
                """, (prenom, nom))
                result = cur.fetchone()
                
                if result:
                    conn.close()
                    print(f"Livreur trouvé par nom/prénom: ID {result['id']}")
                    return result["id"]
            
            # Méthode 2: Chercher par téléphone (si le mot de passe est le téléphone)
            cur.execute("""
                SELECT id FROM employes 
                WHERE role = 'livreur' AND telephone = %s
            """, (password,))
            result = cur.fetchone()
            
            if result:
                conn.close()
                print(f"Livreur trouvé par téléphone: ID {result['id']}")
                return result["id"]
            
            # Méthode 3: Chercher par correspondance exacte du nom
            cur.execute("""
                SELECT id FROM employes 
                WHERE role = 'livreur' 
                AND CONCAT(LOWER(prenom), '.', LOWER(nom)) = LOWER(%s)
            """, (username,))
            result = cur.fetchone()
            
            conn.close()
            
            if result:
                print(f"Livreur trouvé par concaténation: ID {result['id']}")
                return result["id"]
            else:
                print(f"Aucun livreur trouvé pour username: {username}")
                return None
                
        except Exception as e:
            print(f"Erreur lors de la récupération de l'ID livreur: {e}")
            return None

    def _build(self):
        ctk.CTkLabel(self, text="🚚 Mes Livraisons",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")

        dispo_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=10)
        dispo_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(dispo_frame, text="Mon statut :", font=("Segoe UI", 12, "bold")).pack(side="left", padx=12, pady=10)
        self.dispo_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(dispo_frame, text="Disponible",
                      variable=self.dispo_var,
                      onvalue=True, offvalue=False,
                      command=self._toggle_dispo,
                      progress_color=COLORS["success"]).pack(side="left", padx=8)
        ctk.CTkLabel(dispo_frame, text="(Activez pour recevoir des livraisons)",
                     font=("Segoe UI", 10), text_color="#888").pack(side="left", padx=6)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="✅ Accepter",  fg_color=COLORS["success"], **BTN_STYLE, command=self._accept).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="❌ Rejeter",   fg_color=COLORS["danger"],  **BTN_STYLE, command=self._reject).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📦 Marquer livrée", fg_color=COLORS["warning"], **BTN_STYLE, command=self._mark_delivered).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🔄 Actualiser", fg_color=COLORS["accent2"], **BTN_STYLE, command=self.refresh).pack(side="right", padx=3)

        self.tree = make_table(self, ["ID","Client","Téléphone","Adresse","Statut","Total (DT)"])
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._on_select())

    def _on_select(self):
        sel = self.tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def _toggle_dispo(self):
        if self.employe_id:
            EmployeModel.set_disponible(self.employe_id, 1 if self.dispo_var.get() else 0)

    def refresh(self):
        clear_tree(self.tree)
        
        # Nettoyer les anciens messages
        for widget in self.winfo_children():
            if isinstance(widget, ctk.CTkLabel) and widget.cget("text").startswith(("⚠️", "📭")):
                widget.destroy()
        
        if not self.employe_id:
            # Afficher un message plus utile
            msg_label = ctk.CTkLabel(self, text="⚠️ Aucun livreur trouvé.\n\n"
                                   f"Nom d'utilisateur: {self.user.get('username', '')}\n\n"
                                   "Vérifiez que:\n"
                                   "1. Un employé avec rôle 'livreur' existe\n"
                                   "2. Le prénom et nom correspondent au format 'prenom.nom'\n"
                                   "3. Exemple: pour l'employé 'Lucas Durand', username = 'lucas.durand'",
                         text_color=COLORS["warning"], wraplength=500)
            msg_label.pack(pady=20)
            return
        
        # Récupérer les livraisons pour ce livreur
        livraisons = LivraisonModel.get_for_livreur(self.employe_id)
        
        if not livraisons:
            msg_label = ctk.CTkLabel(self, text="📭 Aucune livraison pour le moment.\n\n"
                                   "Les livraisons apparaîtront ici quand l'admin vous les assignera.",
                         text_color=COLORS["text"], wraplength=400)
            msg_label.pack(pady=20)
            return
            
        for l in livraisons:
            self.tree.insert("", "end", iid=l["id"],
                             values=(l["id"], l["client_nom"],
                                     l.get("client_telephone", "Non renseigné"),
                                     l["adresse"][:35], l["statut"],
                                     f'{l["total"]:.2f}'))

    def _get_selected(self):
        if not self.selected_id:
            messagebox.showwarning("Attention","Sélectionne une livraison.")
            return None
        return self.selected_id

    def _accept(self):
        lid = self._get_selected()
        if lid:
            LivraisonModel.update_statut(lid, "acceptee")
            messagebox.showinfo("✅","Livraison acceptée !")
            self.refresh()

    def _reject(self):
        lid = self._get_selected()
        if lid:
            if messagebox.askyesno("Confirmation","Rejeter cette livraison ?"):
                LivraisonModel.update_statut(lid, "rejetee")
                messagebox.showinfo("❌","Livraison rejetée. L'admin sera notifié.")
                self.refresh()

    def _mark_delivered(self):
        lid = self._get_selected()
        if lid:
            LivraisonModel.update_statut(lid, "livree")
            messagebox.showinfo("📦","Livraison marquée comme livrée !")
            self.refresh()