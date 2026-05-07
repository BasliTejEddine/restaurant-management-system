import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import datetime
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import PaiementModel
from database import get_connection

class CaissierStatsModel:
    @staticmethod
    def get_today_stats():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT 
                COALESCE(SUM(montant), 0) AS total,
                COALESCE(SUM(CASE WHEN mode = 'cash' THEN montant ELSE 0 END), 0) AS cash,
                COALESCE(SUM(CASE WHEN mode = 'carte' THEN montant ELSE 0 END), 0) AS carte,
                COALESCE(SUM(CASE WHEN mode = 'virement' THEN montant ELSE 0 END), 0) AS virement,
                COUNT(*) AS count
            FROM paiements 
            WHERE DATE(date_paiement) = CURDATE()
        """)
        stats = cur.fetchone()
        conn.close()
        return {
            "total": float(stats["total"]),
            "cash": float(stats["cash"]),
            "carte": float(stats["carte"]),
            "virement": float(stats["virement"]),
            "count": stats["count"]
        }

    @staticmethod
    def get_today_payments():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT p.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM paiements p 
            JOIN commandes c ON p.commande_id = c.id
            JOIN clients cl ON c.client_id = cl.id
            WHERE DATE(p.date_paiement) = CURDATE()
            ORDER BY p.date_paiement DESC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_all_payments():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT p.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM paiements p 
            JOIN commandes c ON p.commande_id = c.id
            JOIN clients cl ON c.client_id = cl.id
            ORDER BY p.date_paiement DESC
            LIMIT 100
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_unpaid_orders():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE c.id NOT IN (SELECT commande_id FROM paiements)
            AND c.statut NOT IN ('annulee', 'en_attente')
            ORDER BY c.date_commande DESC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_orders_without_serveur():
        """Récupère les commandes qui n'ont pas encore de serveur assigné"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE (c.serveur_id IS NULL OR c.serveur_id = 0)
            AND c.statut NOT IN ('annulee', 'terminee')
            ORDER BY c.date_commande ASC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_serveurs():
        """Récupère la liste des serveurs disponibles"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT id, CONCAT(prenom, ' ', nom) AS nom_complet
            FROM employes 
            WHERE role = 'serveur' AND disponible = 1
            ORDER BY prenom, nom
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def assign_serveur_to_order(commande_id, serveur_id):
        """Assigne un serveur à une commande"""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE commandes 
            SET serveur_id = %s 
            WHERE id = %s
        """, (serveur_id, commande_id))
        conn.commit()
        conn.close()

    @staticmethod
    def get_assigned_orders():
        """Récupère les commandes avec leur serveur assigné"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.id, c.date_commande, c.total, c.statut,
                   CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   CONCAT(e.prenom,' ',e.nom) AS serveur_nom,
                   e.id as serveur_id
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            LEFT JOIN employes e ON c.serveur_id = e.id
            WHERE c.serveur_id IS NOT NULL AND c.serveur_id != 0
            AND c.statut NOT IN ('annulee', 'terminee')
            ORDER BY c.date_commande DESC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_order_details(commande_id):
        """Récupère les détails complets d'une commande"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Récupérer les infos de la commande et du client
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   cl.telephone, cl.email, cl.adresse
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE c.id = %s
        """, (commande_id,))
        commande = cur.fetchone()
        
        # Récupérer les lignes de commande
        cur.execute("""
            SELECT lc.*, p.nom as plat_nom, p.categorie
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            WHERE lc.commande_id = %s
        """, (commande_id,))
        lignes = cur.fetchall()
        
        conn.close()
        return commande, lignes


class CaissierEncaissementsView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.selected_id = None
        self.selected_order_assign = None
        self._build()
        self.refresh()

    def _build(self):
        ctk.CTkLabel(self, text="💰 Encaissements - Gestion des Paiements",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]
                     ).pack(pady=10, padx=15, anchor="w")

        self.summary_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.summary_frame.pack(fill="x", padx=15, pady=5)
        self._update_summary()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(btn_frame, text="➕ Enregistrer un paiement", 
                      fg_color=COLORS["success"], **BTN_STYLE, command=self.open_payment).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="📊 Rapport du jour", 
                      fg_color=COLORS["purple"], **BTN_STYLE, command=self.daily_report).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame, text="🔄 Actualiser", 
                      fg_color=COLORS["accent2"], **BTN_STYLE, command=self.refresh).pack(side="right", padx=3)

        self.tab_view = ctk.CTkTabview(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.tab_view.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.tab_view.add("💰 En attente de paiement")
        self.tab_view.add("✅ Paiements du jour")
        self.tab_view.add("📜 Historique")
        self.tab_view.add("👨‍🍳 Affectation des commandes")
        self.tab_view.add("📋 Commandes assignées")
        
        self.pending_tree = make_table(self.tab_view.tab("💰 En attente de paiement"), 
                                        ["ID", "Client", "Date", "Total (DT)"])
        self.pending_tree.bind("<<TreeviewSelect>>", self._on_pending_select)
        # Ajouter un double-clic pour voir les détails
        self.pending_tree.bind("<Double-1>", self._on_pending_double_click)
        
        self.today_tree = make_table(self.tab_view.tab("✅ Paiements du jour"),
                                      ["ID", "Client", "Commande #", "Montant (DT)", "Mode", "Heure"])
        self.today_tree.bind("<Double-1>", self._on_today_double_click)
        
        self.history_tree = make_table(self.tab_view.tab("📜 Historique"),
                                        ["ID", "Client", "Commande #", "Montant (DT)", "Mode", "Date"])
        self.history_tree.bind("<Double-1>", self._on_history_double_click)
        
        # Onglet d'affectation des commandes
        assign_frame = self.tab_view.tab("👨‍🍳 Affectation des commandes")
        self._build_assign_tab(assign_frame)
        
        # Onglet des commandes assignées
        assigned_frame = self.tab_view.tab("📋 Commandes assignées")
        self._build_assigned_tab(assigned_frame)

    def _build_assign_tab(self, parent):
        """Construit l'interface d'affectation des commandes"""
        # Frame d'information
        info_frame = ctk.CTkFrame(parent, fg_color=COLORS["accent2"], corner_radius=8)
        info_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(info_frame, 
                     text="👨‍🍳 Assigner un serveur à une commande - Sélectionnez une commande puis un serveur",
                     font=("Segoe UI", 11), text_color="white").pack(pady=8)
        
        # Frame principal divisé en deux colonnes
        main_frame = ctk.CTkFrame(parent, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Colonne gauche - Liste des commandes sans serveur
        left_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["card_bg"], corner_radius=10)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        ctk.CTkLabel(left_frame, text="📋 Commandes sans serveur",
                     font=("Segoe UI", 12, "bold")).pack(pady=5)
        
        self.assign_tree = make_table(left_frame, ["ID", "Client", "Date", "Total (DT)", "Statut"])
        self.assign_tree.bind("<<TreeviewSelect>>", self._on_assign_select)
        self.assign_tree.bind("<Double-1>", self._on_assign_double_click)
        
        # Colonne droite - Liste des serveurs
        right_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["card_bg"], corner_radius=10)
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))
        
        ctk.CTkLabel(right_frame, text="👨‍🍳 Serveurs disponibles",
                     font=("Segoe UI", 12, "bold")).pack(pady=5)
        
        # Frame pour la liste des serveurs avec scrollbar
        serveurs_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        serveurs_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Utiliser un CTkScrollableFrame pour la liste des serveurs
        self.serveurs_scroll = ctk.CTkScrollableFrame(serveurs_frame, fg_color=COLORS["card_bg"], height=300)
        self.serveurs_scroll.pack(fill="both", expand=True)
        
        # Boutons d'action
        action_frame = ctk.CTkFrame(parent, fg_color="transparent")
        action_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(action_frame, text="✅ Assigner le serveur", 
                      fg_color=COLORS["success"], **BTN_STYLE,
                      command=self.assign_serveur).pack(side="left", padx=5)
        
        ctk.CTkButton(action_frame, text="🔄 Actualiser", 
                      fg_color=COLORS["accent2"], **BTN_STYLE,
                      command=self.refresh_assign_tab).pack(side="left", padx=5)
        
        # Variable pour stocker le serveur sélectionné
        self.selected_serveur_id = None
        self.serveur_buttons = {}

    def _build_assigned_tab(self, parent):
        """Construit l'interface des commandes déjà assignées"""
        info_frame = ctk.CTkFrame(parent, fg_color=COLORS["accent2"], corner_radius=8)
        info_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(info_frame, 
                     text="📋 Commandes avec serveur assigné - Vue d'ensemble",
                     font=("Segoe UI", 11), text_color="white").pack(pady=8)
        
        self.assigned_tree = make_table(parent, 
                                        ["ID", "Client", "Serveur", "Date", "Total (DT)", "Statut"])
        self.assigned_tree.bind("<Double-1>", self._on_assigned_double_click)
        
        # Bouton d'actualisation
        btn_frame = ctk.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame, text="🔄 Actualiser", 
                      fg_color=COLORS["accent2"], **BTN_STYLE,
                      command=self.refresh_assigned_tab).pack(side="right", padx=3)

    def _update_summary(self):
        for w in self.summary_frame.winfo_children():
            w.destroy()
        stats = CaissierStatsModel.get_today_stats()
        summary_text = f"📊 RÉSUMÉ DU JOUR | Total encaissé: {stats['total']:.2f} DT | "
        summary_text += f"Cash: {stats['cash']:.2f} DT | Carte: {stats['carte']:.2f} DT | "
        summary_text += f"Virement: {stats['virement']:.2f} DT | Transactions: {stats['count']}"
        ctk.CTkLabel(self.summary_frame, text=summary_text,
                     font=("Segoe UI", 12), text_color=COLORS["success"]).pack(pady=8)

    def _on_pending_select(self, event):
        sel = self.pending_tree.selection()
        self.selected_id = int(sel[0]) if sel else None

    def _on_pending_double_click(self, event):
        """Double-clic sur une commande en attente pour afficher les détails"""
        sel = self.pending_tree.selection()
        if sel:
            commande_id = int(sel[0])
            self.show_order_details(commande_id)

    def _on_today_double_click(self, event):
        """Double-clic sur un paiement du jour pour afficher les détails de la commande"""
        sel = self.today_tree.selection()
        if sel:
            # Récupérer l'ID de la commande à partir de la colonne "Commande #"
            values = self.today_tree.item(sel[0], "values")
            if values and len(values) > 2:
                commande_id = int(values[2])
                self.show_order_details(commande_id)

    def _on_history_double_click(self, event):
        """Double-clic sur un historique pour afficher les détails de la commande"""
        sel = self.history_tree.selection()
        if sel:
            values = self.history_tree.item(sel[0], "values")
            if values and len(values) > 2:
                commande_id = int(values[2])
                self.show_order_details(commande_id)

    def _on_assign_double_click(self, event):
        """Double-clic sur une commande à assigner pour afficher les détails"""
        sel = self.assign_tree.selection()
        if sel:
            commande_id = int(sel[0])
            self.show_order_details(commande_id)

    def _on_assigned_double_click(self, event):
        """Double-clic sur une commande assignée pour afficher les détails"""
        sel = self.assigned_tree.selection()
        if sel:
            commande_id = int(sel[0])
            self.show_order_details(commande_id)

    def show_order_details(self, commande_id):
        """Affiche une fenêtre avec les détails de la commande"""
        commande, lignes = CaissierStatsModel.get_order_details(commande_id)
        
        if not commande:
            messagebox.showerror("Erreur", "Commande introuvable")
            return
        
        # Créer la fenêtre modale
        details_window = ctk.CTkToplevel(self)
        details_window.title(f"Détails de la commande #{commande_id}")
        details_window.geometry("600x500")
        details_window.grab_set()  # Modal
        details_window.focus()
        
        # Frame principal avec scrollbar
        main_frame = ctk.CTkScrollableFrame(details_window, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=15)
        
        # En-tête
        ctk.CTkLabel(main_frame, text=f"📋 COMMANDE N° {commande_id}",
                     font=("Segoe UI", 18, "bold"), text_color=COLORS["accent"]).pack(pady=(0, 15))
        
        # Informations client
        client_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["card_bg"], corner_radius=10)
        client_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(client_frame, text="👤 INFORMATIONS CLIENT",
                     font=("Segoe UI", 12, "bold"), text_color=COLORS["accent2"]).pack(anchor="w", padx=10, pady=(10, 5))
        
        client_info = [
            f"Nom: {commande['client_nom']}",
            f"Téléphone: {commande.get('telephone', 'Non renseigné')}",
            f"Email: {commande.get('email', 'Non renseigné')}",
            f"Adresse: {commande.get('adresse', 'Non renseignée')}"
        ]
        
        for info in client_info:
            ctk.CTkLabel(client_frame, text=info, font=("Segoe UI", 11),
                         anchor="w", justify="left").pack(anchor="w", padx=20, pady=2)
        
        # Informations commande
        order_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["card_bg"], corner_radius=10)
        order_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(order_frame, text="📊 INFORMATIONS COMMANDE",
                     font=("Segoe UI", 12, "bold"), text_color=COLORS["accent2"]).pack(anchor="w", padx=10, pady=(10, 5))
        
        order_info = [
            f"Date: {commande['date_commande'].strftime('%d/%m/%Y %H:%M') if commande['date_commande'] else 'Non renseignée'}",
            f"Statut: {commande['statut']}",
            f"Total: {commande['total']:.2f} DT"
        ]
        
        for info in order_info:
            ctk.CTkLabel(order_frame, text=info, font=("Segoe UI", 11),
                         anchor="w", justify="left").pack(anchor="w", padx=20, pady=2)
        
        # Détail des plats commandés
        plats_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["card_bg"], corner_radius=10)
        plats_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(plats_frame, text="🍽️ DÉTAIL DES PLATS",
                     font=("Segoe UI", 12, "bold"), text_color=COLORS["accent2"]).pack(anchor="w", padx=10, pady=(10, 5))
        
        # En-tête du tableau
        header_frame = ctk.CTkFrame(plats_frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(header_frame, text="Plat", font=("Segoe UI", 11, "bold"), width=250, anchor="w").pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Catégorie", font=("Segoe UI", 11, "bold"), width=100, anchor="center").pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Qté", font=("Segoe UI", 11, "bold"), width=50, anchor="center").pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Prix U.", font=("Segoe UI", 11, "bold"), width=70, anchor="center").pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Total", font=("Segoe UI", 11, "bold"), width=70, anchor="center").pack(side="left", padx=5)
        
        ctk.CTkFrame(plats_frame, height=2, fg_color=COLORS["card_bg"]).pack(fill="x", padx=15, pady=2)
        
        # Lignes des plats
        total_plats = 0
        for ligne in lignes:
            ligne_frame = ctk.CTkFrame(plats_frame, fg_color="transparent")
            ligne_frame.pack(fill="x", padx=15, pady=3)
            
            total_ligne = ligne['quantite'] * float(ligne['prix_unitaire'])
            total_plats += total_ligne
            
            ctk.CTkLabel(ligne_frame, text=ligne['plat_nom'], width=250, anchor="w").pack(side="left", padx=5)
            ctk.CTkLabel(ligne_frame, text=ligne['categorie'], width=100, anchor="center").pack(side="left", padx=5)
            ctk.CTkLabel(ligne_frame, text=str(ligne['quantite']), width=50, anchor="center").pack(side="left", padx=5)
            ctk.CTkLabel(ligne_frame, text=f"{float(ligne['prix_unitaire']):.2f} DT", width=70, anchor="center").pack(side="left", padx=5)
            ctk.CTkLabel(ligne_frame, text=f"{total_ligne:.2f} DT", width=70, anchor="center").pack(side="left", padx=5)
        
        ctk.CTkFrame(plats_frame, height=1, fg_color=COLORS["card_bg"]).pack(fill="x", padx=15, pady=5)
        
        # Total
        total_frame = ctk.CTkFrame(plats_frame, fg_color="transparent")
        total_frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(total_frame, text=f"TOTAL COMMANDE: {total_plats:.2f} DT",
                     font=("Segoe UI", 13, "bold"), text_color=COLORS["success"]).pack(side="right", padx=10)
        
        # Boutons
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=15)
        
        ctk.CTkButton(btn_frame, text="🖨️ Imprimer", 
                      fg_color=COLORS["accent2"], **BTN_STYLE,
                      command=lambda: self.print_order_details(commande, lignes)).pack(side="left", padx=10)
        
        ctk.CTkButton(btn_frame, text="❌ Fermer", 
                      fg_color=COLORS["danger"], **BTN_STYLE,
                      command=details_window.destroy).pack(side="right", padx=10)

    def print_order_details(self, commande, lignes):
        """Imprime ou sauvegarde les détails de la commande"""
        report = "=" * 60 + "\n"
        report += "              DETAILS DE COMMANDE\n"
        report += "=" * 60 + "\n\n"
        report += f"Numéro de commande: #{commande['id']}\n"
        report += f"Date: {commande['date_commande'].strftime('%d/%m/%Y %H:%M') if commande['date_commande'] else 'Non renseignée'}\n"
        report += f"Statut: {commande['statut']}\n\n"
        report += "-" * 60 + "\n"
        report += "INFORMATIONS CLIENT\n"
        report += "-" * 60 + "\n"
        report += f"Nom: {commande['client_nom']}\n"
        report += f"Téléphone: {commande.get('telephone', 'Non renseigné')}\n"
        report += f"Email: {commande.get('email', 'Non renseigné')}\n"
        report += f"Adresse: {commande.get('adresse', 'Non renseignée')}\n\n"
        report += "-" * 60 + "\n"
        report += "DETAIL DES PLATS COMMANDES\n"
        report += "-" * 60 + "\n"
        report += f"{'Plat':<30} {'Catégorie':<15} {'Qté':>5} {'Prix U.':>10} {'Total':>10}\n"
        report += "-" * 60 + "\n"
        
        total = 0
        for ligne in lignes:
            total_ligne = ligne['quantite'] * float(ligne['prix_unitaire'])
            total += total_ligne
            report += f"{ligne['plat_nom']:<30} {ligne['categorie']:<15} {ligne['quantite']:>5} {float(ligne['prix_unitaire']):>9.2f} DT {total_ligne:>9.2f} DT\n"
        
        report += "-" * 60 + "\n"
        report += f"{'TOTAL COMMANDE':>60} {total:>9.2f} DT\n"
        report += "=" * 60 + "\n"
        report += f"Document généré le {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
        report += "=" * 60 + "\n"
        
        # Proposer de sauvegarder le fichier
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf")],
            initialfile=f"commande_{commande['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(report)
                messagebox.showinfo("✅", f"Commande #{commande['id']} sauvegardée avec succès !\nEmplacement: {path}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde: {str(e)}")

    def _on_assign_select(self, event):
        """Sélection d'une commande à assigner"""
        sel = self.assign_tree.selection()
        self.selected_order_assign = int(sel[0]) if sel else None

    def refresh(self):
        clear_tree(self.pending_tree)
        for cmd in CaissierStatsModel.get_unpaid_orders():
            self.pending_tree.insert("", "end", iid=cmd["id"],
                                      values=(cmd["id"], cmd["client_nom"],
                                              str(cmd["date_commande"])[:16], f'{cmd["total"]:.2f}'))
        
        clear_tree(self.today_tree)
        for p in CaissierStatsModel.get_today_payments():
            self.today_tree.insert("", "end", iid=p["id"],
                                    values=(p["id"], p["client_nom"], p["commande_id"],
                                            f'{p["montant"]:.2f}', p["mode"],
                                            str(p["date_paiement"])[11:16]))
        
        clear_tree(self.history_tree)
        for p in CaissierStatsModel.get_all_payments():
            self.history_tree.insert("", "end", iid=p["id"],
                                      values=(p["id"], p["client_nom"], p["commande_id"],
                                              f'{p["montant"]:.2f}', p["mode"],
                                              str(p["date_paiement"])[:16]))
        
        # Rafraîchir les onglets d'affectation
        self.refresh_assign_tab()
        self.refresh_assigned_tab()
        self._update_summary()

    def refresh_assign_tab(self):
        """Rafraîchit la liste des commandes sans serveur et des serveurs"""
        # Rafraîchir la liste des commandes
        clear_tree(self.assign_tree)
        orders = CaissierStatsModel.get_orders_without_serveur()
        for cmd in orders:
            self.assign_tree.insert("", "end", iid=cmd["id"],
                                     values=(cmd["id"], cmd["client_nom"],
                                             str(cmd["date_commande"])[:16], 
                                             f'{cmd["total"]:.2f}',
                                             cmd["statut"]))
        
        # Rafraîchir la liste des serveurs
        for widget in self.serveurs_scroll.winfo_children():
            widget.destroy()
        
        self.serveur_buttons.clear()
        serveurs = CaissierStatsModel.get_serveurs()
        
        if not serveurs:
            ctk.CTkLabel(self.serveurs_scroll, text="Aucun serveur disponible",
                         text_color=COLORS["danger"]).pack(pady=20)
        else:
            for s in serveurs:
                btn = ctk.CTkButton(
                    self.serveurs_scroll,
                    text=f"👨‍🍳 {s['nom_complet']}",
                    fg_color=COLORS["card_bg"],
                    text_color=COLORS["text"],
                    hover_color=COLORS["accent2"],
                    anchor="w",
                    corner_radius=8,
                    height=40,
                    command=lambda sid=s['id'], btn_text=s['nom_complet']: self._select_serveur(sid, btn_text)
                )
                btn.pack(fill="x", padx=5, pady=3)
                self.serveur_buttons[s['id']] = btn
        
        # Réinitialiser la sélection du serveur
        self.selected_serveur_id = None

    def _select_serveur(self, serveur_id, serveur_nom):
        """Sélectionne un serveur"""
        self.selected_serveur_id = serveur_id
        
        # Mettre à jour l'apparence des boutons
        for sid, btn in self.serveur_buttons.items():
            if sid == serveur_id:
                btn.configure(fg_color=COLORS["success"], text_color="white")
            else:
                btn.configure(fg_color=COLORS["card_bg"], text_color=COLORS["text"])
        
        # Afficher une notification temporaire
        if hasattr(self, 'status_label'):
            self.status_label.configure(text=f"Serveur sélectionné: {serveur_nom}", 
                                        text_color=COLORS["success"])
        else:
            # Créer un label de statut s'il n'existe pas
            status_frame = self.tab_view.tab("👨‍🍳 Affectation des commandes")
            self.status_label = ctk.CTkLabel(status_frame, text=f"Serveur sélectionné: {serveur_nom}",
                                              font=("Segoe UI", 10))
            self.status_label.pack(pady=5)

    def refresh_assigned_tab(self):
        """Rafraîchit la liste des commandes assignées"""
        clear_tree(self.assigned_tree)
        orders = CaissierStatsModel.get_assigned_orders()
        for cmd in orders:
            self.assigned_tree.insert("", "end", iid=cmd["id"],
                                       values=(cmd["id"], cmd["client_nom"],
                                               cmd.get("serveur_nom", "Non assigné"),
                                               str(cmd["date_commande"])[:16],
                                               f'{cmd["total"]:.2f}',
                                               cmd["statut"]))

    def assign_serveur(self):
        """Assigne le serveur sélectionné à la commande sélectionnée"""
        if not self.selected_order_assign:
            messagebox.showwarning("Attention", "Veuillez sélectionner une commande.")
            return
        
        if not self.selected_serveur_id:
            messagebox.showwarning("Attention", "Veuillez sélectionner un serveur.")
            return
        
        try:
            # Récupérer les infos pour le message de confirmation
            serveurs = CaissierStatsModel.get_serveurs()
            serveur_nom = next((s['nom_complet'] for s in serveurs if s['id'] == self.selected_serveur_id), "le serveur")
            
            if messagebox.askyesno("Confirmation", 
                                   f"Assigner la commande #{self.selected_order_assign} à {serveur_nom} ?"):
                CaissierStatsModel.assign_serveur_to_order(self.selected_order_assign, self.selected_serveur_id)
                messagebox.showinfo("✅", f"Commande #{self.selected_order_assign} assignée à {serveur_nom} avec succès !")
                
                # Rafraîchir les affichages
                self.refresh_assign_tab()
                self.refresh_assigned_tab()
                
                # Réinitialiser les sélections
                self.selected_order_assign = None
                self.selected_serveur_id = None
                
                # Réinitialiser l'affichage des boutons serveur
                for btn in self.serveur_buttons.values():
                    btn.configure(fg_color=COLORS["card_bg"], text_color=COLORS["text"])
                
                if hasattr(self, 'status_label'):
                    self.status_label.configure(text="", text_color=COLORS["text"])
                    
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'assignation : {str(e)}")

    def open_payment(self):
        commandes = CaissierStatsModel.get_unpaid_orders()
        if not commandes:
            messagebox.showinfo("Info", "Aucune commande en attente de paiement.")
            return
        m = Modal(self, "Enregistrer un paiement", height=400)
        cmd_map = {f'#{c["id"]} – {c["client_nom"]} ({c["total"]:.2f} DT)': c for c in commandes}
        cb = m.field("Commande", 0, values=list(cmd_map.keys()))
        cb.set(list(cmd_map.keys())[0])
        montant = m.field("Montant (DT)", 1)
        def on_select(*args):
            c = cmd_map.get(cb.get())
            if c:
                montant.delete(0, "end")
                montant.insert(0, str(c["total"]))
        cb.bind("<<ComboboxSelected>>", on_select)
        on_select()
        mode = m.field("Mode de paiement", 2, values=["cash", "carte", "virement"])
        mode.set("cash")
        def save():
            c = cmd_map.get(cb.get())
            try:
                PaiementModel.add(c["id"], float(montant.get()), mode.get())
                messagebox.showinfo("✅", f"Paiement enregistré pour la commande #{c['id']}")
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def daily_report(self):
        stats = CaissierStatsModel.get_today_stats()
        payments = CaissierStatsModel.get_today_payments()
        report = "=" * 50 + "\n"
        report += "         RAPPORT DE CAISSE DU JOUR\n"
        report += f"         {datetime.now().strftime('%d/%m/%Y')}\n"
        report += "=" * 50 + "\n\n"
        report += f"Total encaissé : {stats['total']:.2f} DT\n"
        report += f"  - Cash       : {stats['cash']:.2f} DT\n"
        report += f"  - Carte      : {stats['carte']:.2f} DT\n"
        report += f"  - Virement   : {stats['virement']:.2f} DT\n"
        report += f"Transactions  : {stats['count']}\n\n"
        report += "-" * 50 + "\n"
        report += "DÉTAIL DES TRANSACTIONS:\n"
        report += "-" * 50 + "\n"
        for p in payments:
            report += f"#{p['commande_id']} | {p['client_nom']} | {p['montant']:.2f} DT | {p['mode']} | {str(p['date_paiement'])[11:16]}\n"
        report += "\n" + "=" * 50 + "\n"
        report += "Fin du rapport\n"
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile=f"rapport_caisse_{datetime.now().strftime('%Y%m%d')}.txt"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
            messagebox.showinfo("✅", "Rapport sauvegardé avec succès !")