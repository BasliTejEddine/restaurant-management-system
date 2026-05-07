import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from database import get_connection
from models import PlatModel, CommandeModel, ReservationModel, LivraisonModel, ClientModel, ClientInviteModel

class ClientConnecteView(ctk.CTkFrame):
    """Vue pour les clients connectés (avec compte)"""
    def __init__(self, parent, user):
        super().__init__(parent, fg_color="transparent")
        self.user = user
        self.client_id = user.get("client_id")
        self.selected_plats = []  # Liste pour stocker les plats sélectionnés
        
        # Si client_id n'est pas défini, essayer de le récupérer
        if not self.client_id:
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            username = user.get("username", "")
            cur.execute("""
                SELECT id FROM clients 
                WHERE email = %s 
                OR LOWER(CONCAT(prenom, '.', nom)) = LOWER(%s)
            """, (username, username))
            client = cur.fetchone()
            conn.close()
            if client:
                self.client_id = client["id"]
                user["client_id"] = client["id"]
        
        self._build()
        self.refresh()

    def _build(self):
        # Header avec infos client
        header = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=12)
        header.pack(fill="x", padx=20, pady=15)
        
        # Récupérer les infos du client
        clients = ClientModel.get_all()
        client = next((c for c in clients if c["id"] == self.client_id), None)
        client_name = f"{client['prenom']} {client['nom']}" if client else "Client"
        
        ctk.CTkLabel(header, text=f"👋 Bonjour {client_name} !",
                     font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=12)
        ctk.CTkLabel(header, text="Bienvenue dans votre espace client",
                     font=("Segoe UI", 12), text_color="#ccc").pack()

        # Onglets
        self.tab_view = ctk.CTkTabview(self, fg_color=COLORS["card_bg"], corner_radius=10)
        self.tab_view.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.tab_view.add("🍽️ Menu")
        self.tab_view.add("📅 Réservations")
        self.tab_view.add("🧾 Mes Commandes")
        self.tab_view.add("📦 Mes Livraisons")
        self.tab_view.add("👤 Mon Profil")
        
        # Remplir chaque onglet
        self._build_menu_tab()
        self._build_reservations_tab()
        self._build_commandes_tab()
        self._build_livraisons_tab()
        self._build_profil_tab()

    def _build_menu_tab(self):
        f = self.tab_view.tab("🍽️ Menu")
        
        # Frame principal avec défilement
        main_frame = ctk.CTkScrollableFrame(f, fg_color="transparent", height=600)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        plats = [p for p in PlatModel.get_all() if p["disponible"]]
        if not plats:
            ctk.CTkLabel(main_frame, text="Aucun plat disponible pour le moment.",
                         text_color=COLORS["warning"]).pack(pady=20)
            return

        categories = {
            "entree": "🥗 Entrées",
            "plat_principal": "🍽️ Plats Principaux",
            "dessert": "🍰 Desserts",
            "boisson": "🥤 Boissons"
        }
        
        # Section sélection des plats
        plat_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["accent2"], corner_radius=10)
        plat_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(plat_frame, text="🍽️ Sélectionnez vos plats",
                     font=("Segoe UI", 14, "bold"), text_color=COLORS["accent"]).pack(pady=10)
        
        self.selected_plats = []
        
        for cat_key, cat_name in categories.items():
            cat_plats = [p for p in plats if p["categorie"] == cat_key]
            if cat_plats:
                cat_label = ctk.CTkLabel(plat_frame, text=cat_name,
                                          font=("Segoe UI", 12, "bold"),
                                          text_color=COLORS["accent"])
                cat_label.pack(anchor="w", padx=15, pady=(10, 5))
                
                # Grille pour les plats de cette catégorie
                grid_frame = ctk.CTkFrame(plat_frame, fg_color="transparent")
                grid_frame.pack(fill="x", padx=15, pady=5)
                
                for i, p in enumerate(cat_plats):
                    row = i // 2
                    col = i % 2
                    
                    plat_card = ctk.CTkFrame(grid_frame, fg_color=COLORS["card_bg"], corner_radius=8)
                    plat_card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
                    
                    ctk.CTkLabel(plat_card, text=p["nom"],
                                 font=("Segoe UI", 11, "bold")).pack(pady=(5, 0))
                    ctk.CTkLabel(plat_card, text=f"{p['prix']:.2f} DT",
                                 font=("Segoe UI", 10), text_color=COLORS["success"]).pack()
                    
                    # Contrôle de quantité
                    qty_frame = ctk.CTkFrame(plat_card, fg_color="transparent")
                    qty_frame.pack(pady=5)
                    
                    qty_var = ctk.IntVar(value=0)
                    qty_label = ctk.CTkLabel(qty_frame, text="0", width=30,
                                              font=("Segoe UI", 12, "bold"))
                    qty_label.pack(side="left", padx=5)
                    
                    def make_add_func(pid, pnom, pprix, qvar, qlbl):
                        def add():
                            current = qvar.get() + 1
                            qvar.set(current)
                            qlbl.configure(text=str(current))
                            self.selected_plats.append({"plat_id": pid, "nom": pnom, 
                                                         "prix": pprix, "quantite": 1})
                            self._update_resume()
                        return add
                    
                    def make_remove_func(pid, qvar, qlbl):
                        def remove():
                            current = qvar.get()
                            if current > 0:
                                qvar.set(current - 1)
                                qlbl.configure(text=str(current - 1))
                                for i, item in enumerate(self.selected_plats):
                                    if item["plat_id"] == pid:
                                        del self.selected_plats[i]
                                        break
                                self._update_resume()
                        return remove
                    
                    ctk.CTkButton(qty_frame, text="-", width=30, height=30,
                                 fg_color=COLORS["danger"],
                                 command=make_remove_func(p["id"], qty_var, qty_label)).pack(side="left")
                    qty_label.pack(side="left", padx=5)
                    ctk.CTkButton(qty_frame, text="+", width=30, height=30,
                                 fg_color=COLORS["success"],
                                 command=make_add_func(p["id"], p["nom"], p["prix"], qty_var, qty_label)).pack(side="left")
                    
                    for j in range(2):
                        grid_frame.grid_columnconfigure(j, weight=1)
        
        # Section livraison
        livraison_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["accent2"], corner_radius=10)
        livraison_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(livraison_frame, text="🚚 Options de livraison",
                     font=("Segoe UI", 13, "bold")).pack(pady=10)
        
        self.livraison_var = ctk.BooleanVar(value=False)
        livraison_check = ctk.CTkCheckBox(livraison_frame, text="Demander une livraison",
                                           variable=self.livraison_var,
                                           command=self._toggle_livraison)
        livraison_check.pack(pady=5)
        
        self.adresse_frame = ctk.CTkFrame(livraison_frame, fg_color="transparent")
        self.adresse_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(self.adresse_frame, text="Adresse de livraison:").pack(anchor="w")
        self.adresse_entry = ctk.CTkEntry(self.adresse_frame, width=400)
        self.adresse_entry.pack(fill="x", pady=5)
        
        clients = ClientModel.get_all()
        client = next((c for c in clients if c["id"] == self.client_id), None)
        if client and client.get("adresse"):
            self.adresse_entry.insert(0, client["adresse"])
        
        self.adresse_frame.pack_forget()  # Caché par défaut
        
        # Résumé de la commande
        resume_frame = ctk.CTkFrame(main_frame, fg_color=COLORS["accent2"], corner_radius=10)
        resume_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(resume_frame, text="📝 Résumé de votre commande",
                     font=("Segoe UI", 13, "bold")).pack(pady=10)
        
        self.resume_text = ctk.CTkTextbox(resume_frame, height=150, width=450)
        self.resume_text.pack(padx=15, pady=10)
        
        self.total_label = ctk.CTkLabel(resume_frame, text="Total: 0.00 DT",
                                         font=("Segoe UI", 14, "bold"),
                                         text_color=COLORS["success"])
        self.total_label.pack(pady=5)
        
        # Bouton de validation
        ctk.CTkButton(main_frame, text="✅ Confirmer la commande", width=300,
                      fg_color=COLORS["success"], command=self._confirmer_commande).pack(pady=15)

    def _update_resume(self):
        """Met à jour le résumé de la commande"""
        # Regrouper les plats identiques
        plats_groupes = {}
        for plat in self.selected_plats:
            if plat["plat_id"] in plats_groupes:
                plats_groupes[plat["plat_id"]]["quantite"] += 1
            else:
                plats_groupes[plat["plat_id"]] = {
                    "plat_id": plat["plat_id"],
                    "quantite": 1,
                    "prix": plat["prix"],
                    "nom": plat["nom"]
                }
        
        plats_list = list(plats_groupes.values())
        total = sum(p["quantite"] * p["prix"] for p in plats_list)
        
        self.resume_text.delete("1.0", "end")
        resume_content = ""
        for p in plats_list:
            resume_content += f"• {p['nom']} x{p['quantite']} = {p['quantite'] * p['prix']:.2f} DT\n"
        self.resume_text.insert("1.0", resume_content)
        self.total_label.configure(text=f"Total: {total:.2f} DT")

    def _toggle_livraison(self):
        """Affiche ou cache le champ d'adresse de livraison"""
        if self.livraison_var.get():
            self.adresse_frame.pack(fill="x", padx=15, pady=5)
        else:
            self.adresse_frame.pack_forget()

    def _confirmer_commande(self):
        """Confirme la commande avec plusieurs plats et option de livraison"""
        if not self.selected_plats:
            messagebox.showwarning("Attention", "Veuillez sélectionner au moins un plat")
            return
        
        # Regrouper les plats identiques
        plats_groupes = {}
        for plat in self.selected_plats:
            if plat["plat_id"] in plats_groupes:
                plats_groupes[plat["plat_id"]]["quantite"] += 1
            else:
                plats_groupes[plat["plat_id"]] = {
                    "plat_id": plat["plat_id"],
                    "quantite": 1,
                    "prix": plat["prix"],
                    "nom": plat["nom"]
                }
        
        plats_list = list(plats_groupes.values())
        total = sum(p["quantite"] * p["prix"] for p in plats_list)
        
        msg = f"📝 Confirmation de commande\n\n"
        msg += "Plats commandés:\n"
        for p in plats_list:
            msg += f"  • {p['nom']} x{p['quantite']} = {p['quantite'] * p['prix']:.2f} DT\n"
        msg += f"\nTotal: {total:.2f} DT\n"
        
        if self.livraison_var.get():
            adresse = self.adresse_entry.get().strip()
            if not adresse:
                messagebox.showwarning("Attention", "Veuillez entrer une adresse de livraison")
                return
            msg += f"\nLivraison à: {adresse}\n"
        
        if not messagebox.askyesno("Confirmation", msg):
            return
        
        try:
            # Créer la commande avec tous les plats
            commande_id = CommandeModel.create_with_multiple_plats(self.client_id, plats_list)
            
            # Ajouter la livraison si demandée
            if self.livraison_var.get():
                LivraisonModel.add(commande_id, self.adresse_entry.get().strip(), None)
                messagebox.showinfo("✅", f"Commande #{commande_id} passée avec succès !\nUn livreur vous contactera pour la livraison.")
            else:
                messagebox.showinfo("✅", f"Commande #{commande_id} passée avec succès !\nElle sera préparée par notre chef.")
            
            # Réinitialiser
            self.selected_plats.clear()
            self._update_resume()
            self.refresh()
            
            # Reconstruire l'onglet menu pour réinitialiser les compteurs
            self.tab_view.delete("🍽️ Menu")
            self.tab_view.add("🍽️ Menu")
            self._build_menu_tab()
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def _commander_plat_simple(self, plat_id, plat_nom, plat_prix):
        """Commande simple d'un seul plat (pour compatibilité)"""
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
                self.refresh()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="✅ Confirmer la commande", width=200,
                      fg_color=COLORS["success"], command=commander).pack(pady=20)

    def _build_reservations_tab(self):
        f = self.tab_view.tab("📅 Réservations")
        
        # Formulaire de réservation
        form_frame = ctk.CTkFrame(f, fg_color=COLORS["accent2"], corner_radius=10)
        form_frame.pack(fill="x", padx=15, pady=10)
        
        ctk.CTkLabel(form_frame, text="Nouvelle réservation",
                     font=("Segoe UI", 14, "bold"), text_color=COLORS["accent"]).pack(pady=10)
        
        grid = ctk.CTkFrame(form_frame, fg_color="transparent")
        grid.pack(padx=20, pady=10)
        
        ctk.CTkLabel(grid, text="Date & Heure:", anchor="w", width=150).grid(row=0, column=0, sticky="w", pady=5)
        self.date_entry = ctk.CTkEntry(grid, width=200)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.date_entry.grid(row=0, column=1, pady=5)
        
        ctk.CTkLabel(grid, text="Nombre de personnes:", anchor="w", width=150).grid(row=1, column=0, sticky="w", pady=5)
        self.nb_entry = ctk.CTkEntry(grid, width=100)
        self.nb_entry.insert(0, "2")
        self.nb_entry.grid(row=1, column=1, sticky="w", pady=5)
        
        ctk.CTkLabel(grid, text="Table souhaitée:", anchor="w", width=150).grid(row=2, column=0, sticky="w", pady=5)
        self.table_entry = ctk.CTkEntry(grid, width=100)
        self.table_entry.insert(0, "1")
        self.table_entry.grid(row=2, column=1, sticky="w", pady=5)
        
        ctk.CTkLabel(grid, text="Notes:", anchor="w", width=150).grid(row=3, column=0, sticky="w", pady=5)
        self.notes_entry = ctk.CTkEntry(grid, width=300)
        self.notes_entry.grid(row=3, column=1, pady=5)
        
        ctk.CTkButton(form_frame, text="📅 Réserver", width=200,
                      fg_color=COLORS["success"], command=self._reserver).pack(pady=10)
        
        # Liste des réservations existantes
        ctk.CTkLabel(f, text="Mes réservations",
                     font=("Segoe UI", 14, "bold"), text_color=COLORS["accent"]).pack(pady=(20, 5))
        
        self.reservations_tree = make_table(f, ["ID", "Date", "Personnes", "Table", "Statut", "⭐"])
        self.reservations_tree.pack(fill="both", expand=True, padx=15, pady=5)

    def _reserver(self):
        try:
            ReservationModel.add(
                self.client_id,
                self.date_entry.get(),
                int(self.nb_entry.get()),
                int(self.table_entry.get()),
                self.notes_entry.get()
            )
            messagebox.showinfo("✅", "Réservation envoyée ! Elle sera confirmée par notre équipe.")
            self.date_entry.delete(0, "end")
            self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
            self.notes_entry.delete(0, "end")
            self.refresh()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def _build_commandes_tab(self):
        f = self.tab_view.tab("🧾 Mes Commandes")
        self.commandes_tree = make_table(f, ["ID", "Date", "Total (DT)", "Statut", "Payé"])
        self.commandes_tree.pack(fill="both", expand=True, padx=15, pady=10)
        
        btn_frame = ctk.CTkFrame(f, fg_color="transparent")
        btn_frame.pack(pady=5)
        ctk.CTkButton(btn_frame, text="📋 Voir détails", fg_color=COLORS["accent2"],
                      command=self._voir_details_commande).pack()

    def _build_livraisons_tab(self):
        f = self.tab_view.tab("📦 Mes Livraisons")
        self.livraisons_tree = make_table(f, ["Commande", "Adresse", "Livreur", "Statut", "Total (DT)"])
        self.livraisons_tree.pack(fill="both", expand=True, padx=15, pady=10)

    def _build_profil_tab(self):
        f = self.tab_view.tab("👤 Mon Profil")
        
        clients = ClientModel.get_all()
        client = next((c for c in clients if c["id"] == self.client_id), None)
        
        if not client:
            ctk.CTkLabel(f, text="Informations non trouvées", text_color=COLORS["danger"]).pack()
            return
        
        info_frame = ctk.CTkFrame(f, fg_color=COLORS["card_bg"], corner_radius=12)
        info_frame.pack(padx=30, pady=20, fill="both", expand=True)
        
        info_text = f"""
        📋 INFORMATIONS PERSONNELLES
        
        Nom complet: {client['prenom']} {client['nom']}
        Email: {client.get('email', 'Non renseigné')}
        Téléphone: {client.get('telephone', 'Non renseigné')}
        Adresse: {client.get('adresse', 'Non renseignée')}
        
        🔑 INFORMATIONS DE CONNEXION
        
        Nom d'utilisateur: {client['prenom'].lower()}.{client['nom'].lower()}
        Mot de passe: {client.get('telephone', 'client123')}
        """
        
        info_label = ctk.CTkLabel(info_frame, text=info_text, font=("Segoe UI", 12),
                                  justify="left", anchor="w", text_color=COLORS["text"])
        info_label.pack(padx=20, pady=20)
        
        ctk.CTkButton(f, text="✏️ Modifier mon profil", width=250,
                      fg_color=COLORS["accent2"], command=self._modifier_profil).pack(pady=10)

    def _modifier_profil(self):
        clients = ClientModel.get_all()
        client = next((c for c in clients if c["id"] == self.client_id), None)
        
        if not client:
            return
        
        m = Modal(self, "Modifier mon profil", height=500)
        nom = m.field("Nom", 0)
        nom.insert(0, client["nom"])
        prenom = m.field("Prénom", 1)
        prenom.insert(0, client["prenom"])
        tel = m.field("Téléphone", 2)
        tel.insert(0, client.get("telephone", ""))
        email = m.field("Email", 3)
        email.insert(0, client.get("email", ""))
        adresse = m.field("Adresse", 4)
        adresse.insert(0, client.get("adresse", ""))
        
        def save():
            try:
                ClientModel.update(self.client_id, nom.get(), prenom.get(),
                                   tel.get(), email.get(), adresse.get())
                messagebox.showinfo("✅", "Profil mis à jour !")
                m.destroy()
                self._build_profil_tab()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ctk.CTkButton(m, text="💾 Enregistrer", fg_color=COLORS["success"], command=save).pack(pady=15)

    def _voir_details_commande(self):
        sel = self.commandes_tree.selection()
        if not sel:
            messagebox.showwarning("Attention", "Sélectionnez une commande")
            return
        item = self.commandes_tree.item(sel[0])
        cmd_id = item['values'][0]
        
        lignes = CommandeModel.get_lignes(cmd_id)
        m = Modal(self, f"Détails Commande #{cmd_id}", height=400, width=500)
        tree = make_table(m, ["Plat", "Qté", "Prix unit.", "Sous-total"])
        total = 0
        for l in lignes:
            st = l["quantite"] * l["prix_unitaire"]
            total += st
            tree.insert("", "end", values=(l["plat_nom"], l["quantite"],
                                           f'{l["prix_unitaire"]:.2f}', f'{st:.2f}'))
        ctk.CTkLabel(m, text=f"TOTAL: {total:.2f} DT", font=("Segoe UI", 14, "bold"),
                     text_color=COLORS["accent"]).pack(pady=10)

    def refresh(self):
        # Rafraîchir les réservations
        clear_tree(self.reservations_tree)
        reservations = ClientInviteModel.get_client_reservations(self.client_id)
        for r in reservations:
            rating = "⭐" * r.get("rating", 0) if r.get("rating", 0) > 0 else "—"
            self.reservations_tree.insert("", "end", iid=r["id"],
                                          values=(r["id"], str(r["date_reservation"])[:16],
                                                  r["nb_personnes"], r["table_numero"] or "—",
                                                  r["statut"], rating))
        
        # Rafraîchir les commandes
        clear_tree(self.commandes_tree)
        commandes = ClientInviteModel.get_client_orders(self.client_id)
        for c in commandes:
            paye = "✅" if c.get("est_paye", 0) > 0 else "❌"
            self.commandes_tree.insert("", "end", iid=c["id"],
                                       values=(c["id"], str(c["date_commande"])[:16],
                                               f'{c["total"]:.2f}', c["statut"], paye))
        
        # Rafraîchir les livraisons
        clear_tree(self.livraisons_tree)
        livraisons = ClientInviteModel.get_client_deliveries(self.client_id)
        for l in livraisons:
            self.livraisons_tree.insert("", "end", values=(
                f"#{l['commande_id']}", l["adresse"][:40],
                l.get("livreur_nom", "—") or "—", l["statut"], f'{l["total"]:.2f}'
            ))