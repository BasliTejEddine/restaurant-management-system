import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import CommandeModel, PlatModel
from database import get_connection

# Classes de stats pour le chef
class ChefStatsModel:
    @staticmethod
    def get_orders_to_prepare():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT DISTINCT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE c.statut = 'en_cours'
            ORDER BY c.date_commande ASC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_order_plats(commande_id):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT lc.*, p.nom AS plat_nom, p.en_preparation
            FROM lignes_commande lc 
            JOIN plats p ON lc.plat_id = p.id
            WHERE lc.commande_id = %s
        """, (commande_id,))
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_plats_in_preparation():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT lc.commande_id, lc.plat_id, p.nom AS plat_nom, 
                   CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM lignes_commande lc 
            JOIN plats p ON lc.plat_id = p.id
            JOIN commandes c ON lc.commande_id = c.id
            JOIN clients cl ON c.client_id = cl.id
            WHERE p.en_preparation = 1 AND c.statut = 'en_cours'
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def mark_order_in_preparation(commande_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE plats p 
            JOIN lignes_commande lc ON lc.plat_id = p.id
            SET p.en_preparation = 1
            WHERE lc.commande_id = %s
        """, (commande_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def mark_plat_ready(plat_key):
        try:
            parts = plat_key.split('_')
            if len(parts) >= 2:
                plat_id = parts[-1]
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("UPDATE plats SET en_preparation = 0 WHERE id = %s", (plat_id,))
                conn.commit()
                conn.close()
                return True
        except Exception as e:
            print(f"Erreur dans mark_plat_ready: {e}")
        return False
    
    @staticmethod
    def check_all_plats_ready(commande_id):
        """Vérifie si tous les plats d'une commande sont prêts"""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT COUNT(*) as total, 
                   SUM(CASE WHEN p.en_preparation = 1 THEN 1 ELSE 0 END) as en_preparation
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            WHERE lc.commande_id = %s
        """, (commande_id,))
        result = cur.fetchone()
        conn.close()
        
        if result:
            total = result[0]
            en_preparation = result[1] if result[1] else 0
            return en_preparation == 0 and total > 0
        return False

class ChefView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.selected_plat_id = None
        self.selected_commande_id = None
        self._build()
        self.refresh()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=12)
        header.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(header, text="👨‍🍳 Espace Chef - Gestion de la Cuisine",
                     font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=12)

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(toolbar, text="🔄 Actualiser", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.refresh).pack(side="right", padx=3)

        # Tabview avec 2 onglets
        self.tab_view = ctk.CTkTabview(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.tab_view.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.tab_view.add("🍳 Commandes à préparer")
        self.tab_view.add("✅ Plats en préparation")
        
        # Onglet 1 - Commandes à préparer
        pending_frame = self.tab_view.tab("🍳 Commandes à préparer")
        btn_frame1 = ctk.CTkFrame(pending_frame, fg_color="transparent")
        btn_frame1.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame1, text="🍳 Commencer préparation", fg_color=COLORS["warning"], 
                      **BTN_STYLE, command=self.start_preparation).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame1, text="📋 Voir détails", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.view_commande_details).pack(side="left", padx=3)
        
        self.pending_orders_tree = make_table(pending_frame, ["Commande #", "Client", "Heure", "Plats à préparer"])
        self.pending_orders_tree.bind("<<TreeviewSelect>>", self._on_order_select)
        
        # Onglet 2 - Plats en préparation
        prep_frame = self.tab_view.tab("✅ Plats en préparation")
        btn_frame2 = ctk.CTkFrame(prep_frame, fg_color="transparent")
        btn_frame2.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame2, text="✅ Marquer prêt", fg_color=COLORS["success"], 
                      **BTN_STYLE, command=self.mark_ready).pack(side="left", padx=3)
        
        self.preparation_tree = make_table(prep_frame, ["Plat", "Commande #", "Client", "Statut"])
        self.preparation_tree.bind("<<TreeviewSelect>>", self._on_plat_select)

    def _on_order_select(self, event):
        sel = self.pending_orders_tree.selection()
        if sel:
            self.selected_commande_id = int(sel[0])

    def _on_plat_select(self, event):
        sel = self.preparation_tree.selection()
        if sel:
            self.selected_plat_id = sel[0]

    def refresh(self):
        # Rafraîchir commandes à préparer
        clear_tree(self.pending_orders_tree)
        for cmd in ChefStatsModel.get_orders_to_prepare():
            plats = ChefStatsModel.get_order_plats(cmd["id"])
            plats_str = ", ".join([f"{p['plat_nom']} x{p['quantite']}" for p in plats[:3]])
            if len(plats) > 3:
                plats_str += f" +{len(plats)-3}"
            self.pending_orders_tree.insert("", "end", iid=cmd["id"],
                                              values=(cmd["id"], cmd["client_nom"], 
                                                      str(cmd["date_commande"])[11:16],
                                                      plats_str))
        
        # Rafraîchir plats en préparation
        clear_tree(self.preparation_tree)
        for plat in ChefStatsModel.get_plats_in_preparation():
            self.preparation_tree.insert("", "end", iid=f"{plat['commande_id']}_{plat['plat_id']}",
                                          values=(plat["plat_nom"], plat["commande_id"],
                                                  plat["client_nom"], "🍳 En préparation"))

    def start_preparation(self):
        if not self.selected_commande_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        ChefStatsModel.mark_order_in_preparation(self.selected_commande_id)
        messagebox.showinfo("✅", f"Préparation commencée pour la commande #{self.selected_commande_id}")
        self.refresh()

    def mark_ready(self):
        if not self.selected_plat_id:
            messagebox.showwarning("Attention", "Sélectionnez un plat.")
            return
        
        # Extraire le plat_id et la commande_id
        parts = self.selected_plat_id.split('_')
        commande_id = int(parts[0]) if len(parts) >= 2 else None
        plat_id = int(parts[-1]) if len(parts) >= 2 else None
        
        # Marquer le plat comme prêt
        if ChefStatsModel.mark_plat_ready(self.selected_plat_id):
            messagebox.showinfo("✅", "Plat marqué comme prêt !")
            
            # Vérifier si tous les plats de la commande sont prêts
            if commande_id and ChefStatsModel.check_all_plats_ready(commande_id):
                CommandeModel.update_statut(commande_id, "prete")
                messagebox.showinfo("🎉", f"Tous les plats de la commande #{commande_id} sont prêts !\nLa commande est maintenant disponible pour le service.")
            
            self.refresh()
        else:
            messagebox.showerror("Erreur", "Erreur lors du marquage du plat")

    def view_commande_details(self):
        if not self.selected_commande_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        lignes = CommandeModel.get_lignes(self.selected_commande_id)
        m = Modal(self, f"Détails Commande #{self.selected_commande_id}", height=400, width=500)
        tree = make_table(m, ["Plat", "Quantité", "Prix unit.", "Statut"])
        total = 0
        for l in lignes:
            statut = "🍳 En préparation" if l.get("en_preparation") else "⏳ En attente"
            st = l["quantite"] * l["prix_unitaire"]
            total += st
            tree.insert("", "end", values=(l["plat_nom"], l["quantite"],
                                           f'{l["prix_unitaire"]:.2f}', statut))
        ctk.CTkLabel(m, text=f"TOTAL: {total:.2f} DT", font=("Segoe UI", 14, "bold"),
                     text_color=COLORS["accent"]).pack(pady=10)
        ctk.CTkButton(m, text="Fermer", fg_color=COLORS["accent2"], command=m.destroy).pack(pady=10)