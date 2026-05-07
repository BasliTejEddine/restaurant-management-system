# Import des vues principales
from views.login import LoginWindow
from views.dashboard import DashboardView

# Import des vues admin
from views.admin.plats import PlatsView
from views.admin.clients import ClientsView
from views.admin.commandes import CommandesView
from views.admin.paiements import PaiementsView
from views.admin.factures import BillsView
from views.admin.employes import EmployesView
from views.admin.livraisons import LivraisonsView
from views.admin.reservations import ReservationsView
from views.admin.utilisateurs import UtilisateursView

# Import des vues chef
from views.chef.main import ChefView
from views.chef.cuisine import ChefCuisineView

# Import des vues livreur
from views.livreur.livraisons import LivreurLivraisonsView

# Import des vues serveur
from views.serveur.main import ServeurView

# Import des vues caissier
from views.caissier.encaissements import CaissierEncaissementsView

# Import des vues client
from views.client.invite import ClientInviteView
from views.client.menu import ClientMenuView
from views.client.reservations import ClientReservationsView
from views.client.commandes import ClientCommandesView
from views.client.livraisons import ClientLivraisonsView
from views.client.profil import ClientProfilView