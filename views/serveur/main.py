# views/serveur/main.py
import customtkinter as ctk
from tkinter import messagebox
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import CommandeModel, ReservationModel, EmployeModel
from database import get_connection


class ServeurStatsModel:
    @staticmethod
    def get_active_orders(serveur_id):
        """Récupère les commandes actives (en_cours) du serveur"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   r.table_numero
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            LEFT JOIN reservations r ON r.client_id = c.client_id 
                AND DATE(r.date_reservation) = DATE(c.date_commande)
            WHERE c.serveur_id = %s AND c.statut IN ('en_cours', 'prete')
            ORDER BY c.date_commande DESC
        """, (serveur_id,))
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_pending_orders(serveur_id):
        """Récupère les commandes en attente du serveur"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE c.statut = 'en_attente' AND c.serveur_id = %s
            ORDER BY c.date_commande ASC
        """, (serveur_id,))
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_ready_orders(serveur_id):
        """Récupère les commandes prêtes du serveur"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   r.table_numero
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            LEFT JOIN reservations r ON r.client_id = c.client_id 
                AND DATE(r.date_reservation) = DATE(c.date_commande)
            WHERE c.serveur_id = %s AND c.statut = 'prete'
            ORDER BY c.date_commande DESC
        """, (serveur_id,))
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_reservations():
        """Récupère les réservations à venir"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT r.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom, cl.telephone
            FROM reservations r 
            JOIN clients cl ON r.client_id = cl.id
            WHERE r.date_reservation >= NOW() - INTERVAL 1 DAY
            ORDER BY r.date_reservation ASC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_table_status(table_numero):
        """Vérifie le statut d'une table"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Vérifier si la table est occupée par une commande en cours
        cur.execute("""
            SELECT c.id, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            WHERE c.statut = 'en_cours' 
            AND EXISTS (
                SELECT 1 FROM reservations r 
                WHERE r.client_id = c.client_id AND r.table_numero = %s
                AND DATE(r.date_reservation) = DATE(c.date_commande)
            )
            LIMIT 1
        """, (table_numero,))
        occupee = cur.fetchone()
        
        if occupee:
            conn.close()
            return {"occupee": True, "reservee": False, "client": occupee["client_nom"], "heure": None}
        
        # Vérifier si la table est réservée
        cur.execute("""
            SELECT r.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
            FROM reservations r 
            JOIN clients cl ON r.client_id = cl.id
            WHERE r.table_numero = %s AND r.statut = 'confirmee'
            AND r.date_reservation > NOW()
            ORDER BY r.date_reservation ASC
            LIMIT 1
        """, (table_numero,))
        reservee = cur.fetchone()
        
        conn.close()
        
        if reservee:
            return {"occupee": False, "reservee": True, 
                    "client": reservee["client_nom"], 
                    "heure": str(reservee["date_reservation"])[11:16]}
        
        return {"occupee": False, "reservee": False, "client": None, "heure": None}

    @staticmethod
    def assign_table_to_reservation(reservation_id, table_numero):
        """Assigne une table à une réservation"""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE reservations SET table_numero = %s WHERE id = %s", 
                    (table_numero, reservation_id))
        conn.commit()
        conn.close()


class ServeurView(ctk.CTkFrame):
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.employe_id = self._get_serveur_id_from_username(user.get("username", ""))
        self.selected_order_id = None
        self.selected_reservation_id = None
        self._build()
        self.refresh()

    def _get_serveur_id_from_username(self, username):
        """Récupère l'ID de l'employé serveur à partir du nom d'utilisateur"""
        try:
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            # Le username dans utilisateurs est comme "thomas.dubois"
            parts = username.split('.')
            if len(parts) == 2:
                prenom, nom = parts[0], parts[1]
                cur.execute("""
                    SELECT id FROM employes 
                    WHERE role = 'serveur' 
                    AND LOWER(prenom) = LOWER(%s) 
                    AND LOWER(nom) = LOWER(%s)
                """, (prenom, nom))
            else:
                # Si le format n'est pas prenom.nom
                cur.execute("""
                    SELECT id FROM employes 
                    WHERE role = 'serveur' 
                    AND LOWER(CONCAT(prenom, '.', nom)) = LOWER(%s)
                """, (username,))
            
            result = cur.fetchone()
            conn.close()
            
            if result:
                print(f"Serveur trouvé: ID {result['id']}")
                return result["id"]
            
            print(f"Aucun serveur trouvé pour: {username}")
            return None
        except Exception as e:
            print(f"Erreur lors de la récupération de l'ID serveur: {e}")
            return None

    def _build(self):
        """Construit l'interface utilisateur"""
        header = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=12)
        header.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(header, text="🍽️ Espace Serveur",
                     font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=12)

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=15, pady=5)
        ctk.CTkButton(toolbar, text="🔄 Actualiser", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.refresh).pack(side="right", padx=3)

        self.tab_view = ctk.CTkTabview(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.tab_view.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.tab_view.add("📋 Commandes actives")
        self.tab_view.add("⏳ Commandes en attente")
        self.tab_view.add("✅ Commandes prêtes")
        self.tab_view.add("📅 Réservations")
        self.tab_view.add("👥 Tables")
        
        # Onglet 1 - Commandes actives
        active_frame = self.tab_view.tab("📋 Commandes actives")
        btn_frame1 = ctk.CTkFrame(active_frame, fg_color="transparent")
        btn_frame1.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame1, text="✅ Marquer prête", fg_color=COLORS["success"], 
                      **BTN_STYLE, command=self.mark_ready).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame1, text="📋 Voir détails", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.view_order_details).pack(side="left", padx=3)
        
        self.active_tree = make_table(active_frame, ["ID", "Table", "Client", "Heure", "Statut", "Total (DT)"])
        self.active_tree.bind("<<TreeviewSelect>>", self._on_active_select)
        
        # Onglet 2 - Commandes en attente
        pending_frame = self.tab_view.tab("⏳ Commandes en attente")
        btn_frame2 = ctk.CTkFrame(pending_frame, fg_color="transparent")
        btn_frame2.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame2, text="✅ Valider", fg_color=COLORS["success"], 
                      **BTN_STYLE, command=self.validate_order).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame2, text="❌ Refuser", fg_color=COLORS["danger"], 
                      **BTN_STYLE, command=self.reject_order).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame2, text="📋 Voir détails", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.view_pending_details).pack(side="left", padx=3)
        
        self.pending_tree = make_table(pending_frame, ["ID", "Client", "Heure", "Total (DT)"])
        self.pending_tree.bind("<<TreeviewSelect>>", self._on_pending_select)
        
        # Onglet 3 - Commandes prêtes
        ready_frame = self.tab_view.tab("✅ Commandes prêtes")
        btn_frame3 = ctk.CTkFrame(ready_frame, fg_color="transparent")
        btn_frame3.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame3, text="🍽️ Marquer livrée", fg_color=COLORS["success"], 
                      **BTN_STYLE, command=self.mark_as_delivered).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame3, text="📋 Voir détails", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.view_ready_order_details).pack(side="left", padx=3)
        
        self.ready_tree = make_table(ready_frame, ["ID", "Table", "Client", "Heure", "Total (DT)"])
        self.ready_tree.bind("<<TreeviewSelect>>", self._on_ready_select)
        
        # Onglet 4 - Réservations
        resa_frame = self.tab_view.tab("📅 Réservations")
        btn_frame4 = ctk.CTkFrame(resa_frame, fg_color="transparent")
        btn_frame4.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btn_frame4, text="✅ Confirmer", fg_color=COLORS["success"], 
                      **BTN_STYLE, command=self.confirm_reservation).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame4, text="❌ Annuler", fg_color=COLORS["danger"], 
                      **BTN_STYLE, command=self.cancel_reservation).pack(side="left", padx=3)
        ctk.CTkButton(btn_frame4, text="📝 Assigner table", fg_color=COLORS["accent2"], 
                      **BTN_STYLE, command=self.assign_table).pack(side="left", padx=3)
        
        self.reservation_tree = make_table(resa_frame, ["ID", "Client", "Téléphone", "Date", "Personnes", "Table", "Statut"])
        self.reservation_tree.bind("<<TreeviewSelect>>", self._on_reservation_select)
        
        # Onglet 5 - Tables
        tables_frame = self.tab_view.tab("👥 Tables")
        self._build_tables_view(tables_frame)

    def _build_tables_view(self, parent):
        """Construit la vue des tables"""
        info_frame = ctk.CTkFrame(parent, fg_color=COLORS["accent2"], corner_radius=8)
        info_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(info_frame, text="🏠 Plan de salle - État des tables",
                     font=("Segoe UI", 12, "bold"), text_color="white").pack(pady=8)
        
        tables_grid = ctk.CTkFrame(parent, fg_color="transparent")
        tables_grid.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.table_buttons = {}
        for i in range(1, 11):
            row = (i-1) // 5
            col = (i-1) % 5
            btn = ctk.CTkButton(tables_grid, text=f"Table {i}", fg_color=COLORS["success"],
                                width=100, height=80, corner_radius=8,
                                font=("Segoe UI", 10), text_color="white")
            btn.grid(row=row, column=col, padx=10, pady=10)
            self.table_buttons[i] = btn

    def _on_active_select(self, event):
        """Sélection d'une commande active"""
        sel = self.active_tree.selection()
        self.selected_order_id = int(sel[0]) if sel else None

    def _on_pending_select(self, event):
        """Sélection d'une commande en attente"""
        sel = self.pending_tree.selection()
        self.selected_order_id = int(sel[0]) if sel else None

    def _on_ready_select(self, event):
        """Sélection d'une commande prête"""
        sel = self.ready_tree.selection()
        self.selected_order_id = int(sel[0]) if sel else None

    def _on_reservation_select(self, event):
        """Sélection d'une réservation"""
        sel = self.reservation_tree.selection()
        self.selected_reservation_id = int(sel[0]) if sel else None

    def refresh(self):
        """Rafraîchit toutes les données affichées"""
        # Rafraîchir commandes actives
        clear_tree(self.active_tree)
        for cmd in ServeurStatsModel.get_active_orders(self.employe_id):
            self.active_tree.insert("", "end", iid=cmd["id"],
                                     values=(cmd["id"], cmd.get("table_numero", "—"),
                                             cmd["client_nom"], str(cmd["date_commande"])[11:16],
                                             cmd["statut"], f'{cmd["total"]:.2f}'))
        
        # Rafraîchir commandes en attente
        clear_tree(self.pending_tree)
        for cmd in ServeurStatsModel.get_pending_orders(self.employe_id):
            self.pending_tree.insert("", "end", iid=cmd["id"],
                                      values=(cmd["id"], cmd["client_nom"],
                                              str(cmd["date_commande"])[11:16], f'{cmd["total"]:.2f}'))
        
        # Rafraîchir commandes prêtes
        clear_tree(self.ready_tree)
        for cmd in ServeurStatsModel.get_ready_orders(self.employe_id):
            self.ready_tree.insert("", "end", iid=cmd["id"],
                                   values=(cmd["id"], cmd.get("table_numero", "—"),
                                           cmd["client_nom"], str(cmd["date_commande"])[11:16],
                                           f'{cmd["total"]:.2f}'))
        
        # Rafraîchir réservations
        clear_tree(self.reservation_tree)
        for r in ServeurStatsModel.get_reservations():
            self.reservation_tree.insert("", "end", iid=r["id"],
                                          values=(r["id"], r["client_nom"], r.get("telephone", ""),
                                                  str(r["date_reservation"])[:16], r["nb_personnes"],
                                                  r.get("table_numero", "—"), r["statut"]))
        
        # Rafraîchir l'affichage des tables
        for i in range(1, 11):
            if i in self.table_buttons:
                status = ServeurStatsModel.get_table_status(i)
                if status["occupee"]:
                    self.table_buttons[i].configure(fg_color=COLORS["danger"],
                                                     text=f"Table {i}\nOccupée\n{status['client']}")
                elif status["reservee"]:
                    self.table_buttons[i].configure(fg_color=COLORS["warning"],
                                                     text=f"Table {i}\nRéservée\n{status['heure']}")
                else:
                    self.table_buttons[i].configure(fg_color=COLORS["success"],
                                                     text=f"Table {i}\nLibre")

    def mark_ready(self):
        """Marque une commande comme prête"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        CommandeModel.update_statut(self.selected_order_id, "prete")
        messagebox.showinfo("✅", f"Commande #{self.selected_order_id} marquée comme prête !")
        self.refresh()

    def mark_as_delivered(self):
        """Marque une commande comme livrée au client"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        
        if messagebox.askyesno("Confirmation", f"Confirmez-vous que la commande #{self.selected_order_id} a été livrée au client ?"):
            CommandeModel.update_statut(self.selected_order_id, "terminee")
            messagebox.showinfo("✅", f"Commande #{self.selected_order_id} marquée comme livrée !")
            self.refresh()

    def view_ready_order_details(self):
        """Affiche les détails d'une commande prête"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        
        self._show_order_details()

    def view_order_details(self):
        """Affiche les détails d'une commande"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        
        self._show_order_details()

    def view_pending_details(self):
        """Affiche les détails d'une commande en attente"""
        self.view_order_details()

    def _show_order_details(self):
        """Affiche les détails d'une commande (méthode interne)"""
        lignes = CommandeModel.get_lignes(self.selected_order_id)
        m = Modal(self, f"Détails Commande #{self.selected_order_id}", height=400, width=500)
        tree = make_table(m, ["Plat", "Qté", "Prix unit.", "Sous-total"])
        total = 0
        for l in lignes:
            st = l["quantite"] * l["prix_unitaire"]
            total += st
            tree.insert("", "end", values=(l["plat_nom"], l["quantite"],
                                           f'{l["prix_unitaire"]:.2f}', f'{st:.2f}'))
        ctk.CTkLabel(m, text=f"TOTAL: {total:.2f} DT", font=("Segoe UI", 14, "bold"),
                     text_color=COLORS["accent"]).pack(pady=10)
        ctk.CTkButton(m, text="Fermer", fg_color=COLORS["accent2"], command=m.destroy).pack(pady=10)

    def validate_order(self):
        """Valide une commande et l'envoie en cuisine"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        if self.employe_id:
            CommandeModel.assign_serveur(self.selected_order_id, self.employe_id)
        CommandeModel.update_statut(self.selected_order_id, "en_cours")
        messagebox.showinfo("✅", f"Commande #{self.selected_order_id} validée et envoyée en cuisine !")
        self.refresh()

    def reject_order(self):
        """Refuse une commande"""
        if not self.selected_order_id:
            messagebox.showwarning("Attention", "Sélectionnez une commande.")
            return
        if messagebox.askyesno("Confirmation", f"Refuser la commande #{self.selected_order_id} ?"):
            CommandeModel.update_statut(self.selected_order_id, "annulee")
            messagebox.showinfo("❌", "Commande refusée.")
            self.refresh()

    def confirm_reservation(self):
        """Confirme une réservation"""
        if not self.selected_reservation_id:
            messagebox.showwarning("Attention", "Sélectionnez une réservation.")
            return
        ReservationModel.update_statut(self.selected_reservation_id, "confirmee")
        messagebox.showinfo("✅", "Réservation confirmée !")
        self.refresh()

    def cancel_reservation(self):
        """Annule une réservation"""
        if not self.selected_reservation_id:
            messagebox.showwarning("Attention", "Sélectionnez une réservation.")
            return
        if messagebox.askyesno("Confirmation", "Annuler cette réservation ?"):
            ReservationModel.update_statut(self.selected_reservation_id, "annulee")
            messagebox.showinfo("❌", "Réservation annulée.")
            self.refresh()

    def assign_table(self):
        """Assigne une table à une réservation"""
        if not self.selected_reservation_id:
            messagebox.showwarning("Attention", "Sélectionnez une réservation.")
            return
        m = Modal(self, "Assigner une table", height=250)
        
        # Créer un menu déroulant pour choisir la table
        table_var = ctk.StringVar(value="1")
        ctk.CTkLabel(m, text="Numéro de table:", font=("Segoe UI", 12)).pack(pady=(20, 5))
        table_menu = ctk.CTkOptionMenu(m, values=[str(i) for i in range(1, 11)], variable=table_var)
        table_menu.pack(pady=5)
        
        def save():
            try:
                ServeurStatsModel.assign_table_to_reservation(
                    self.selected_reservation_id, int(table_var.get())
                )
                messagebox.showinfo("✅", "Table assignée avec succès !")
                self.refresh()
                m.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="✅ Assigner", fg_color=COLORS["success"], command=save).pack(pady=15)