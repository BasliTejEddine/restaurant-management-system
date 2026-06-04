import customtkinter as ctk
import sys
import os

# Ajouter le chemin du projet pour les imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import initialize_database, get_connection
from config import ROLE_MENUS, COLORS, BTN_STYLE

# Imports des vues
from views.login import LoginWindow
from views.dashboard import DashboardView

# Imports des vues admin
from views.admin.plats import PlatsView
from views.admin.clients import ClientsView
from views.admin.commandes import CommandesView
from views.admin.paiements import PaiementsView
from views.admin.factures import BillsView
from views.admin.employes import EmployesView
from views.admin.livraisons import LivraisonsView
from views.admin.reservations import ReservationsView
from views.admin.utilisateurs import UtilisateursView
from views.admin.ai_assistant import AIAssistantView

# Imports des vues chef
from views.chef.main import ChefView
from views.chef.cuisine import ChefCuisineView

# Imports des vues livreur
from views.livreur.livraisons import LivreurLivraisonsView

# Imports des vues serveur
from views.serveur.main import ServeurView

# Imports des vues caissier
from views.caissier.encaissements import CaissierEncaissementsView

# Imports des vues client
from views.client.invite import ClientInviteView
from views.client.menu import ClientMenuView
from views.client.reservations import ClientReservationsView
from views.client.commandes import ClientCommandesView
from views.client.livraisons import ClientLivraisonsView
from views.client.profil import ClientProfilView
from views.client.connecte import ClientConnecteView


class RestaurantApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🍽️  Gestion Restaurant")
        self.geometry("1280x760")
        self.minsize(1100, 650)
        self.current_user = None
        self.withdraw()
        self._do_login()

    def _do_login(self):
        LoginWindow(self, on_success=self._on_login)

    def _on_login(self, user):
        self.current_user = user
    
        # Si c'est un client connecté, récupérer son client_id
        if user.get("role") == "client" and not user.get("is_guest"):
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            
            # Chercher le client par email ou par nom/prénom
            username = user.get("username", "")
            
            # Essayer de trouver le client correspondant
            cur.execute("""
                SELECT id FROM clients 
                WHERE email = %s 
                OR (LOWER(CONCAT(prenom, '.', nom)) = LOWER(%s))
                OR (LOWER(CONCAT(prenom, nom)) = LOWER(REPLACE(%s, '.', '')))
            """, (username, username, username))
            
            client = cur.fetchone()
            conn.close()
            
            if client:
                user["client_id"] = client["id"]
            else:
                # Si on ne trouve pas, essayer avec le téléphone comme mot de passe
                conn = get_connection()
                cur = conn.cursor(dictionary=True)
                cur.execute("SELECT id FROM clients WHERE telephone = %s", (user.get("password", ""),))
                client = cur.fetchone()
                conn.close()
                if client:
                    user["client_id"] = client["id"]
    
        self.deiconify()
        self._build_ui()

    def _build_ui(self):
        # Nettoyer l'interface existante
        for w in self.winfo_children():
            w.destroy()

        role = self.current_user.get("role", "client")
        name = self.current_user.get("username", "Invité")
        is_guest = self.current_user.get("is_guest", False)

        # Si c'est un client (connecté ou invité)
        if role == "client":
            self._build_client_ui(is_guest)
            return

        # Sinon, construire l'interface avec sidebar pour les autres rôles
        self._build_sidebar(role, name)
        self._build_content()
        
        # Afficher la première vue
        first = ROLE_MENUS.get(role, [("🏠  Dashboard", "dashboard")])[0][1]
        self.show_view(first)

    def _build_client_ui(self, is_guest):
        """Construire l'interface client (invité ou connecté)"""
        top = ctk.CTkFrame(self, fg_color=COLORS["sidebar_bg"], height=56, corner_radius=0)
        top.pack(fill="x")
        top.pack_propagate(False)
        
        ctk.CTkLabel(top, text="🍽️  Restaurant – Espace Client",
                     font=("Segoe UI", 16, "bold"), text_color="white"
                     ).place(relx=0.02, rely=0.5, anchor="w")
        
        # Bouton de déconnexion/déconnexion
        btn_text = "🚪 Quitter" if is_guest else "🚪 Se déconnecter"
        ctk.CTkButton(top, text=btn_text, width=200, height=34, 
                      fg_color=COLORS["accent"],
                      command=self._logout).place(relx=0.98, rely=0.5, anchor="e")

        main = ctk.CTkFrame(self, fg_color="#0d0d1a", corner_radius=0)
        main.pack(fill="both", expand=True)
        
        # Si c'est un invité, afficher la vue invité, sinon la vue client connecté
        if is_guest:
            ClientInviteView(main).pack(fill="both", expand=True)
        else:
            ClientConnecteView(main, self.current_user).pack(fill="both", expand=True)

    def _build_sidebar(self, role, name):
        """Construire la barre latérale"""
        self.sidebar = ctk.CTkFrame(self, width=230, fg_color=COLORS["sidebar_bg"], corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color=COLORS["accent"], height=70, corner_radius=0)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)
        ctk.CTkLabel(logo_frame, text="🍽️  Restaurant",
                     font=("Segoe UI", 16, "bold"), text_color="white"
                     ).place(relx=0.5, rely=0.5, anchor="center")

        # Badge utilisateur
        badge = ctk.CTkFrame(self.sidebar, fg_color=COLORS["accent2"], corner_radius=8)
        badge.pack(fill="x", padx=10, pady=8)
        role_icons = {"admin": "🛡️", "chef": "👨‍🍳", "livreur": "🚚", "serveur": "🍽️", "caissier": "💰"}
        ctk.CTkLabel(badge, text=f'{role_icons.get(role, "👤")} {name}',
                     font=("Segoe UI", 12, "bold"), text_color=COLORS["text"]).pack(pady=6)
        ctk.CTkLabel(badge, text=role.upper(),
                     font=("Segoe UI", 9), text_color="#aaa").pack(pady=(0, 6))

        # Boutons de navigation
        menus = ROLE_MENUS.get(role, [])
        self.nav_buttons = {}
        for label, key in menus:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w",
                fg_color="transparent", hover_color=COLORS["accent2"],
                font=("Segoe UI", 13), height=44, corner_radius=0,
                command=lambda k=key: self.show_view(k)
            )
            btn.pack(fill="x", pady=1)
            self.nav_buttons[key] = btn

        # Bouton déconnexion
        ctk.CTkButton(self.sidebar, text="🚪 Déconnexion", anchor="w",
                      fg_color="transparent", hover_color=COLORS["danger"],
                      text_color=COLORS["danger"],
                      font=("Segoe UI", 13), height=44, corner_radius=0,
                      command=self._logout).pack(side="bottom", fill="x", pady=1)
        
        ctk.CTkLabel(self.sidebar, text="v2.0 – 2025",
                     font=("Segoe UI", 10), text_color="#555").pack(side="bottom", pady=5)

    def _build_content(self):
        """Construire la zone de contenu principal"""
        self.content = ctk.CTkFrame(self, fg_color="#0d0d1a", corner_radius=0)
        self.content.pack(side="right", fill="both", expand=True)
        self.current_view = None

    def show_view(self, key):
        """Afficher la vue correspondant à la clé"""
        # Mettre à jour l'apparence des boutons
        if hasattr(self, "nav_buttons"):
            for k, btn in self.nav_buttons.items():
                btn.configure(fg_color=COLORS["accent"] if k == key else "transparent")
        
        # Détruire la vue actuelle
        if hasattr(self, "current_view") and self.current_view:
            self.current_view.destroy()

        user = self.current_user
        role = user.get("role", "admin")

        # Mapping des vues
        view_map = {
            # Admin
            "dashboard": lambda: DashboardView(self.content),
            "plats": lambda: PlatsView(self.content),
            "clients": lambda: ClientsView(self.content),
            "commandes": lambda: CommandesView(self.content, readonly=True),
            "paiements": lambda: PaiementsView(self.content, readonly=True),
            "factures": lambda: BillsView(self.content),
            "employes": lambda: EmployesView(self.content),
            "livraisons": lambda: LivraisonsView(self.content),
            "reservations": lambda: ReservationsView(self.content),
            "utilisateurs": lambda: UtilisateursView(self.content),
            "ai_assistant": lambda: AIAssistantView(self.content, user),
            # Chef
            "chef_main": lambda: ChefView(self.content, user),
            
            # Livreur
            "livreur_livraisons": lambda: LivreurLivraisonsView(self.content, user),
            # Serveur
            "serveur_main": lambda: ServeurView(self.content, user),
            # Caissier
            "caissier_main": lambda: CaissierEncaissementsView(self.content, user),
        }
        
        factory = view_map.get(key)
        if factory:
            self.current_view = factory()
            self.current_view.pack(fill="both", expand=True)

    def _logout(self):
        """Déconnexion"""
        self.current_user = None
        for w in self.winfo_children():
            w.destroy()
        self.withdraw()
        self._do_login()


if __name__ == "__main__":
    try:
        print("Initialisation de la base de données...")
        initialize_database()
        print("Base de données OK")
    except Exception as e:
        print(f"\n❌ Erreur base de données: {e}")
        print("\nAssurez-vous que:")
        print("- MySQL/MariaDB est installé et en cours d'exécution")
        print("- L'utilisateur 'root' a accès à MySQL")
        print("- Les configurations dans 'database.py' sont correctes")
        sys.exit(1)

    # Lancer l'application
    app = RestaurantApp()
    app.mainloop()