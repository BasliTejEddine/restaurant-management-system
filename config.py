import customtkinter as ctk

# Configuration de l'apparence
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Couleurs
COLORS = {
    "sidebar_bg":  "#1a1a2e",
    "card_bg":     "#16213e",
    "accent":      "#e94560",
    "accent2":     "#0f3460",
    "text":        "#eaeaea",
    "success":     "#2ecc71",
    "warning":     "#f39c12",
    "danger":      "#e74c3c",
    "purple":      "#6c5ce7",
}

# Style des boutons
BTN_STYLE = {"corner_radius": 8, "height": 36}

# Menus par rôle
ROLE_MENUS = {
    "admin": [
        ("🏠  Dashboard",    "dashboard"),
        ("🍔  Plats",        "plats"),
        ("👤  Clients",      "clients"),
        ("🧾  Commandes",    "commandes"),
        ("💳  Paiements",    "paiements"),
        ("📄  Factures",     "factures"),
        ("👨‍🍳  Employés",     "employes"),
        ("🚚  Livraisons",   "livraisons"),
        ("📅  Réservations", "reservations"),
        ("🔑  Utilisateurs", "utilisateurs"),
        ("🤖 Assistant IA", "ai_assistant")
    ],
    "chef": [
        ("👨‍🍳  Cuisine",      "chef_main"),
    ],
    "livreur": [
        ("🚚  Mes Livraisons","livreur_livraisons"),
    ],
    "serveur": [
        ("🍽️  Service",      "serveur_main"),
    ],
    "caissier": [
        ("💰  Encaissements", "caissier_main"),
    ],
    "client": [
        ("🍽️  Menu",         "client_menu"),
        ("📅  Réservations", "client_reservations"),
        ("🧾  Mes Commandes", "client_commandes"),
        ("📦  Mes Livraisons", "client_livraisons"),
        ("👤  Mon Profil",   "client_profil"),
    ],
}