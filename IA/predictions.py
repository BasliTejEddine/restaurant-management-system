# ia/predictions.py
from datetime import datetime, timedelta
from collections import defaultdict
import random
from database import get_connection

class SalesPredictor:
    """Prédit les ventes pour optimiser les stocks et le personnel"""
    
    @staticmethod
    def predict_sales_for_day(target_date):
        """Prédit le chiffre d'affaires pour une date donnée"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        jour_semaine = target_date.weekday()  # 0 = lundi
        est_weekend = jour_semaine >= 5
        
        # Récupérer les ventes historiques
        cur.execute("""
            SELECT 
                DATE(date_paiement) as date,
                SUM(montant) as total
            FROM paiements
            WHERE date_paiement > DATE_SUB(NOW(), INTERVAL 90 DAY)
            GROUP BY DATE(date_paiement)
        """)
        
        historique = cur.fetchall()
        conn.close()
        
        if len(historique) < 10:
            # Pas assez de données -> prédiction simple
            base = 800 if est_weekend else 500
            variation = random.uniform(0.8, 1.2)
            return round(base * variation, 2)
        
        # Calculer la moyenne par jour de semaine
        avg_by_weekday = defaultdict(list)
        for h in historique:
            date = h["date"]
            if isinstance(date, str):
                date = datetime.strptime(str(date), "%Y-%m-%d")
            weekday = date.weekday()
            avg_by_weekday[weekday].append(float(h["total"]))
        
        for wd in avg_by_weekday:
            avg_by_weekday[wd] = sum(avg_by_weekday[wd]) / len(avg_by_weekday[wd])
        
        # Prédiction
        if jour_semaine in avg_by_weekday:
            prediction = avg_by_weekday[jour_semaine]
        else:
            prediction = 600
        
        # Facteur d'ajustement
        adjustment = 1.0
        if est_weekend:
            adjustment *= 1.4
        
        # Variation aléatoire réaliste (±15%)
        adjustment *= random.uniform(0.85, 1.15)
        
        return round(prediction * adjustment, 2)
    
    @staticmethod
    def predict_stock_needed(days_ahead=7):
        """Prédit les quantités à commander pour les plats populaires"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Récupérer la consommation moyenne par plat
        cur.execute("""
            SELECT 
                p.id, p.nom,
                AVG(lc.quantite) as avg_per_day,
                COUNT(*) as total_sold
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            WHERE lc.commande_id IN (
                SELECT id FROM commandes 
                WHERE date_commande > DATE_SUB(NOW(), INTERVAL 30 DAY)
            )
            GROUP BY p.id
            ORDER BY total_sold DESC
            LIMIT 20
        """)
        
        popular_plats = cur.fetchall()
        conn.close()
        
        predictions = []
        for plat in popular_plats:
            besoin = plat["avg_per_day"] * days_ahead * 1.2  # +20% marge de sécurité
            predictions.append({
                "plat_id": plat["id"],
                "nom": plat["nom"],
                "avg_daily": round(plat["avg_per_day"], 1),
                "recommended_stock": round(besoin),
                "current_stock": "À vérifier"
            })
        
        return predictions
    
    @staticmethod
    def get_best_selling_time():
        """Analyse les meilleurs créneaux horaires"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        cur.execute("""
            SELECT 
                HOUR(date_commande) as heure,
                COUNT(*) as nb_commandes,
                SUM(total) as chiffre
            FROM commandes
            WHERE date_commande > DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY HOUR(date_commande)
            ORDER BY nb_commandes DESC
        """)
        
        results = cur.fetchall()
        conn.close()
        
        top_hours = results[:3] if results else []
        return top_hours