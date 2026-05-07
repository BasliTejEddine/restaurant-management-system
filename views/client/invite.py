import customtkinter as ctk
from tkinter import messagebox
import tkinter as tk
from tkinter import ttk
from datetime import datetime
from config import COLORS, BTN_STYLE
from components.table import make_table, clear_tree
from components.modal import Modal
from models import PlatModel, CommandeModel, ReservationModel, LivraisonModel, ClientModel, ClientInviteModel
from database import get_connection

class ClientInviteView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.client_id = None
        self.client_info = None
        self.is_guest_mode = True
        self.user = None
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["accent2"], corner_radius=12)
        header.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(header, text="🍽️  Bienvenue !",
                     font=("Segoe UI", 18, "bold"), text_color="white").pack(pady=12)

        mode_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=12)
        mode_frame.pack(fill="x", padx=20, pady=8)
        
        ctk.CTkLabel(mode_frame, text="Choisissez votre mode :",
                     font=("Segoe UI", 14, "bold")).pack(pady=(12, 8))
        
        mode_buttons = ctk.CTkFrame(mode_frame, fg_color="transparent")
        mode_buttons.pack(pady=8)
        
        self.guest_btn = ctk.CTkButton(mode_buttons, text="👤 Mode Invité (Sans compte)", 
                                        fg_color=COLORS["accent2"], width=200,
                                        command=self._activate_guest_mode)
        self.guest_btn.pack(side="left", padx=10, pady=5)
        
        self.register_btn = ctk.CTkButton(mode_buttons, text="📝 Créer un compte", 
                                           fg_color=COLORS["success"], width=200,
                                           command=self._activate_register_mode)
        self.register_btn.pack(side="left", padx=10, pady=5)
        
        self.content_canvas = tk.Canvas(self, bg="#0d0d1a", highlightthickness=0)
        self.content_scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.content_canvas.yview)
        self.content_scrollable = ctk.CTkFrame(self.content_canvas, fg_color="transparent")
        
        self.content_scrollable.bind("<Configure>", lambda e: self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all")))
        self.content_canvas.create_window((0, 0), window=self.content_scrollable, anchor="nw", width=self.content_canvas.winfo_width())
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_canvas.bind("<Configure>", lambda e: self.content_canvas.itemconfig(1, width=e.width))
        
        self.content_canvas.pack(side="left", fill="both", expand=True, padx=20, pady=10)
        self.content_scrollbar.pack(side="right", fill="y")
        
        self._activate_guest_mode()

    def _activate_guest_mode(self):
        self.is_guest_mode = True
        self.client_id = None
        self.client_info = None
        self.user = None  
        self.guest_btn.configure(fg_color=COLORS["accent"])
        self.register_btn.configure(fg_color=COLORS["accent2"])
        
        for widget in self.content_scrollable.winfo_children():
            widget.destroy()
        
        guest_frame = ctk.CTkFrame(self.content_scrollable, fg_color=COLORS["card_bg"], corner_radius=12)
        guest_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(guest_frame, text="👤 Mode Invité",
                     font=("Segoe UI", 16, "bold"), text_color=COLORS["accent"]).pack(pady=15)
        
        ctk.CTkLabel(guest_frame, text="Vous pouvez naviguer et voir le menu, mais pour passer une commande,",
                     font=("Segoe UI", 12)).pack()
        ctk.CTkLabel(guest_frame, text="faire une réservation ou demander une livraison, vous devez vous identifier.",
                     font=("Segoe UI", 12)).pack()
        
        self._show_menu_preview(guest_frame)

    def _show_menu_preview(self, parent):
        menu_frame = ctk.CTkFrame(parent, fg_color=COLORS["accent2"], corner_radius=10)
        menu_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        ctk.CTkLabel(menu_frame, text="🍽️ Aperçu du Menu",
                     font=("Segoe UI", 14, "bold"), text_color=COLORS["accent"]).pack(pady=10)
        
        plats = PlatModel.get_all()
        categories = {
            "entree": "🥗 Entrées",
            "plat_principal": "🍽️ Plats Principaux",
            "dessert": "🍰 Desserts",
            "boisson": "🥤 Boissons"
        }
        
        menu_canvas = tk.Canvas(menu_frame, bg="#16213e", highlightthickness=0, height=500)
        menu_scrollbar = ttk.Scrollbar(menu_frame, orient="vertical", command=menu_canvas.yview)
        scrollable_menu_frame = ctk.CTkFrame(menu_canvas, fg_color="transparent")
        
        scrollable_menu_frame.bind("<Configure>", lambda e: menu_canvas.configure(scrollregion=menu_canvas.bbox("all")))
        menu_canvas.create_window((0, 0), window=scrollable_menu_frame, anchor="nw")
        menu_canvas.configure(yscrollcommand=menu_scrollbar.set)
        menu_canvas.bind("<Configure>", lambda e: menu_canvas.itemconfig(1, width=e.width))
        
        menu_canvas.pack(side="left", fill="both", expand=True)
        menu_scrollbar.pack(side="right", fill="y")
        
        row = 0
        for cat_key, cat_name in categories.items():
            cat_plats = [p for p in plats if p["categorie"] == cat_key and p["disponible"]]
            if cat_plats:
                ctk.CTkLabel(scrollable_menu_frame, text=cat_name,
                             font=("Segoe UI", 13, "bold"), text_color=COLORS["accent"]).grid(row=row, column=0, columnspan=2, sticky="w", pady=(10, 5), padx=10)
                row += 1
                for p in cat_plats:
                    ctk.CTkLabel(scrollable_menu_frame, text=f"• {p['nom']}", 
                                 font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", padx=20, pady=2)
                    ctk.CTkLabel(scrollable_menu_frame, text=f"{p['prix']:.2f} DT",
                                 font=("Segoe UI", 11), text_color=COLORS["success"]).grid(row=row, column=1, sticky="e", padx=20, pady=2)
                    row += 1

    def _activate_register_mode(self):
        self.is_guest_mode = False
        self.guest_btn.configure(fg_color=COLORS["accent2"])
        self.register_btn.configure(fg_color=COLORS["accent"])
        
        for widget in self.content_scrollable.winfo_children():
            widget.destroy()
        self._show_registration_form()

    def _show_registration_form(self):
        id_frame = ctk.CTkFrame(self.content_scrollable, fg_color=COLORS["card_bg"], corner_radius=12)
        id_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(id_frame, text="📝 Création de compte",
                     font=("Segoe UI", 16, "bold"), text_color=COLORS["accent"]).pack(pady=15)
        
        ctk.CTkLabel(id_frame, text="Remplissez ces informations pour créer votre compte client",
                     font=("Segoe UI", 11), text_color="#888").pack()

        grid = ctk.CTkFrame(id_frame, fg_color="transparent")
        grid.pack(padx=30, pady=15)

        fields = [
            ("Prénom *", "prenom"), 
            ("Nom *", "nom"), 
            ("Téléphone * (numérique uniquement)", "tel"),
            ("Email * (ex: nom@domaine.com)", "email"),
            ("Adresse (optionnelle)", "adresse")
        ]
        self.entries = {}
        for i, (lbl, key) in enumerate(fields):
            ctk.CTkLabel(grid, text=lbl, anchor="w", width=200).grid(row=i, column=0, sticky="w", pady=6, padx=(0,10))
            e = ctk.CTkEntry(grid, width=300)
            e.grid(row=i, column=1, sticky="w", pady=6)
            self.entries[key] = e

        ctk.CTkButton(id_frame, text="✅ Créer mon compte", width=250,
                      fg_color=COLORS["success"], command=self._confirm_create_account).pack(pady=15)
        
        ctk.CTkButton(id_frame, text="🔑 J'ai déjà un compte", width=250,
                      fg_color=COLORS["accent2"], command=self._show_login_form).pack(pady=5)

    def _show_login_form(self):
        for widget in self.content_scrollable.winfo_children():
            widget.destroy()
        
        login_frame = ctk.CTkFrame(self.content_scrollable, fg_color=COLORS["card_bg"], corner_radius=12)
        login_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(login_frame, text="🔐 Connexion Client",
                     font=("Segoe UI", 16, "bold"), text_color=COLORS["accent"]).pack(pady=15)
        
        ctk.CTkLabel(login_frame, text="Nom d'utilisateur",
                     font=("Segoe UI", 12)).pack(pady=(10, 0))
        self.login_username = ctk.CTkEntry(login_frame, width=300, placeholder_text="prenom.nom")
        self.login_username.pack(pady=5)
        
        ctk.CTkLabel(login_frame, text="Mot de passe",
                     font=("Segoe UI", 12)).pack(pady=(10, 0))
        self.login_password = ctk.CTkEntry(login_frame, width=300, show="*", placeholder_text="Votre mot de passe")
        self.login_password.pack(pady=5)
        
        ctk.CTkButton(login_frame, text="Se connecter", width=200,
                      fg_color=COLORS["accent"], command=self._do_client_login).pack(pady=15)
        
        ctk.CTkButton(login_frame, text="← Retour à l'inscription", width=200,
                      fg_color=COLORS["accent2"], command=self._show_registration_form).pack(pady=5)
        
        self.login_error = ctk.CTkLabel(login_frame, text="", text_color=COLORS["danger"])
        self.login_error.pack(pady=5)

    def _validate_email(self, email):
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def _validate_telephone(self, telephone):
        return telephone.isdigit() if telephone else False

    def _check_existing_client_by_email(self, email):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, nom, prenom, telephone FROM clients WHERE email = %s", (email,))
        result = cur.fetchone()
        conn.close()
        return result

    def _confirm_create_account(self):
        prenom = self.entries["prenom"].get().strip()
        nom = self.entries["nom"].get().strip()
        telephone = self.entries["tel"].get().strip()
        email = self.entries["email"].get().strip()
        adresse = self.entries["adresse"].get().strip()
        
        if not prenom or not nom:
            messagebox.showwarning("Attention", "Prénom et Nom sont obligatoires.")
            return
        if not email:
            messagebox.showwarning("Attention", "L'email est obligatoire.")
            return
        if not self._validate_email(email):
            messagebox.showwarning("Attention", "Format d'email invalide.\nExemple: nom@domaine.com")
            return
        if not telephone:
            messagebox.showwarning("Attention", "Le numéro de téléphone est obligatoire.")
            return
        if not self._validate_telephone(telephone):
            messagebox.showwarning("Attention", "Le numéro de téléphone doit contenir uniquement des chiffres.")
            return
        
        existing_client = self._check_existing_client_by_email(email)
        if existing_client:
            existing_id, existing_nom, existing_prenom, existing_tel = existing_client
            msg = f"❌ Un compte existe déjà avec cet email !\n\nClient: {existing_prenom} {existing_nom}\nEmail: {email}"
            messagebox.showwarning("Compte existant", msg)
            return
        
        msg = f"📝 Confirmation de création de compte\n\n"
        msg += f"Prénom: {prenom}\n"
        msg += f"Nom: {nom}\n"
        msg += f"Téléphone: {telephone}\n"
        msg += f"Email: {email}\n"
        msg += f"Adresse: {adresse if adresse else 'Non renseignée'}\n\n"
        msg += f"Souhaitez-vous créer votre compte avec ces informations ?"
        
        if not messagebox.askyesno("Confirmation", msg):
            return
        
        self._create_account(prenom, nom, telephone, email, adresse)

    def _create_account(self, prenom, nom, telephone, email, adresse):
        try:
            self.client_id = ClientInviteModel.create_client_account(
                nom, prenom, telephone, email, adresse
            )
            self.client_info = {
                "id": self.client_id,
                "nom": nom,
                "prenom": prenom,
                "telephone": telephone,
                "email": email,
                "adresse": adresse
            }
            
            self.user = {
                "role": "client",
                "username": f"{prenom.lower()}.{nom.lower()}",
                "client_id": self.client_id,
                "is_guest": False
            }
            
            msg = f"✅ Compte créé avec succès !\n\n"
            msg += f"Nom d'utilisateur: {prenom.lower()}.{nom.lower()}\n"
            msg += f"Mot de passe: {telephone}\n\n"
            msg += f"Bienvenue {prenom} {nom} !"
            messagebox.showinfo("Compte créé", msg)
            
            self.is_guest_mode = False
            for widget in self.content_scrollable.winfo_children():
                widget.destroy()
            
            self._build_client_space()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la création du compte: {str(e)}")

    def _do_client_login(self):
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()
        
        from models import AuthModel
        user = AuthModel.login(username, password)
        
        if user and user.get("role") == "client":
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            
            # Chercher le client par email ou par nom/prénom
            cur.execute("""
                SELECT * FROM clients 
                WHERE email = %s 
                OR LOWER(CONCAT(prenom, '.', nom)) = LOWER(%s)
                OR telephone = %s
            """, (username, username, password))
            
            client = cur.fetchone()
            conn.close()
            
            if client:
                self.client_id = client["id"]
                self.client_info = client
                
                # Créer l'objet user
                self.user = {
                    "role": "client",
                    "username": username,
                    "client_id": client["id"],
                    "is_guest": False
                }
                
                for widget in self.content_scrollable.winfo_children():
                    widget.destroy()
                self._build_client_space()
            else:
                self.login_error.configure(text="❌ Impossible de récupérer vos informations")
        else:
            self.login_error.configure(text="❌ Identifiants incorrects")

    def _build_client_space(self):
        for widget in self.content_scrollable.winfo_children():
            widget.destroy()
        
        # Importer ClientConnecteView ici pour éviter l'import circulaire
        from views.client.connecte import ClientConnecteView
        
        # Afficher la vue client connecté
        client_view = ClientConnecteView(self.content_scrollable, self.user)
        client_view.pack(fill="both", expand=True)