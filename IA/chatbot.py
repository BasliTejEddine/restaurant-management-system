# ia/chatbot.py
import re
from datetime import datetime
from database import get_connection

class RestaurantChatbot:
    """Assistant IA pour répondre aux questions des clients"""
    
    INTENTS = {
        "horaires": {
            "patterns": ["horaire", "ouverture", "fermeture", "quand ouvrez", "jusqu'à quelle heure"],
            "response": "🕐 Nos horaires :\n• Lundi-Vendredi: 11h00 - 22h00\n• Samedi-Dimanche: 10h00 - 23h00\nLa cuisine ferme 30min avant la fermeture."
        },
        "menu": {
            "patterns": ["menu", "carte", "plat", "boisson", "dessert", "que proposez"],
            "response": "🍽️ Notre menu complet est disponible dans l'onglet 'Menu'. Nous proposons:\n• Entrées\n• Plats principaux\n• Desserts\n• Boissons"
        },
        "reservation": {
            "patterns": ["reserver", "reservation", "table", "anniversaire", "groupe"],
            "response": "📅 Pour réserver, utilisez l'onglet 'Réservations'. Vous pouvez aussi nous appeler au +216 XX XXX XXX pour les groupes de plus de 8 personnes."
        },
        "livraison": {
            "patterns": ["livraison", "delivery", "livrer", "commander à domicile"],
            "response": "🚚 Nous livrons dans tout Tunis. Délai moyen: 45min. Minimum de commande: 15 DT. Livraison gratuite au-delà de 30 DT."
        },
        "paiement": {
            "patterns": ["payer", "paiement", "carte", "cash", "virement", "cb"],
            "response": "💳 Modes de paiement acceptés:\n• Espèces (cash)\n• Carte bancaire\n• Virement bancaire\n• Mobile Money"
        },
        "specialites": {
            "patterns": ["specialite", "plat signature", "chef", "recommandation"],
            "response": "👨‍🍳 Nos spécialités:\n• Couscous royal\n• Tajine tunisien\n• Méchoui traditionnel\n• Baklawa maison"
        },
        "contact": {
            "patterns": ["contact", "telephone", "adresse", "email", "ou êtes"],
            "response": "📍 Adresse: 123 Avenue Habib Bourguiba, Tunis\n📞 Téléphone: +216 XX XXX XXX\n📧 Email: contact@restaurant.tn"
        }
    }
    
    @staticmethod
    def process_message(message):
        """Traite un message utilisateur et retourne une réponse IA"""
        message = message.lower().strip()
        
        # Détecter l'intention
        for intent, data in RestaurantChatbot.INTENTS.items():
            for pattern in data["patterns"]:
                if pattern in message:
                    return data["response"]
        
        # Réponses par défaut
        default_responses = [
            "Merci pour votre message ! Pour toute question, consultez notre menu ou contactez-nous directement.",
            "Je suis là pour vous aider ! Que souhaitez-vous savoir ? (horaires, menu, réservation, livraison, paiement)",
            "Désolé, je n'ai pas compris. Pouvez-vous reformuler ?"
        ]
        
        # Vérifier si c'est une commande
        if re.search(r"commander|je veux|j'aimerais", message):
            return "🍽️ Pour passer commande, allez dans l'onglet 'Menu' et sélectionnez vos plats. Un serveur prendra votre commande rapidement."
        
        return default_responses[0]
    
    @staticmethod
    def get_menu_recommendation(preferences=None):
        """Génère des recommandations personnalisées"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Récupérer les plats les mieux notés (basé sur les commandes)
        cur.execute("""
            SELECT p.nom, p.prix, p.categorie, COUNT(*) as popularite
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            WHERE p.disponible = 1
            GROUP BY p.id
            ORDER BY popularite DESC
            LIMIT 5
        """)
        
        top_plats = cur.fetchall()
        conn.close()
        
        response = "🌟 Nos recommandations du moment :\n\n"
        for p in top_plats:
            response += f"• {p['nom']} - {p['prix']:.2f} DT (⭐ très populaire)\n"
        
        return response