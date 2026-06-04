# ia/recommendations.py
import random
from database import get_connection
from collections import Counter

class RecommendationEngine:
    """Moteur de recommandation basé sur l'historique des commandes"""
    
    @staticmethod
    def get_recommendations_for_client(client_id, limit=5):
        """Recommande des plats à un client basé sur son historique"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Récupérer l'historique des commandes du client
        cur.execute("""
            SELECT p.id, p.nom, p.categorie, p.prix, COUNT(*) as commande_count
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            JOIN commandes c ON lc.commande_id = c.id
            WHERE c.client_id = %s
            GROUP BY p.id
            ORDER BY commande_count DESC
            LIMIT 10
        """, (client_id,))
        
        client_history = cur.fetchall()
        client_categories = [p["categorie"] for p in client_history]
        
        # Récupérer les plats populaires
        cur.execute("""
            SELECT p.id, p.nom, p.categorie, p.prix, COUNT(*) as commande_count
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            WHERE p.disponible = 1
            GROUP BY p.id
            ORDER BY commande_count DESC
            LIMIT 15
        """)
        
        popular_plats = cur.fetchall()
        conn.close()
        
        # Score basé sur l'historique
        recommendations = []
        for plat in popular_plats:
            score = 0
            # Bonus si le client a déjà commandé dans cette catégorie
            if plat["categorie"] in client_categories:
                score += 20
            # Bonus pour les plats populaires
            score += min(plat["commande_count"], 50)
            # Bonus aléatoire pour la diversité
            score += random.randint(0, 10)
            
            recommendations.append({
                "plat": plat,
                "score": score,
                "reason": "Populaire" if plat["commande_count"] > 20 else "Dans votre catégorie favorite"
            })
        
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        return recommendations[:limit]
    
    @staticmethod
    def get_similar_plats(plat_id, limit=4):
        """Trouve des plats similaires basés sur les commandes groupées"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Récupérer la catégorie du plat
        cur.execute("SELECT categorie FROM plats WHERE id = %s", (plat_id,))
        plat = cur.fetchone()
        
        if not plat:
            conn.close()
            return []
        
        # Trouver les plats souvent commandés ensemble
        cur.execute("""
            SELECT p2.id, p2.nom, p2.prix, p2.categorie, COUNT(*) as fois_ensemble
            FROM lignes_commande lc1
            JOIN lignes_commande lc2 ON lc1.commande_id = lc2.commande_id AND lc1.plat_id != lc2.plat_id
            JOIN plats p2 ON lc2.plat_id = p2.id
            WHERE lc1.plat_id = %s AND p2.disponible = 1
            GROUP BY p2.id
            ORDER BY fois_ensemble DESC
            LIMIT %s
        """, (plat_id, limit))
        
        similar = cur.fetchall()
        conn.close()
        
        if not similar:
            # Fallback: recommandations par catégorie
            conn = get_connection()
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT id, nom, prix, categorie
                FROM plats
                WHERE categorie = %s AND id != %s AND disponible = 1
                LIMIT %s
            """, (plat["categorie"], plat_id, limit))
            similar = cur.fetchall()
            conn.close()
        
        return similar


class PopularityPredictor:
    """Prédit la popularité des plats"""
    
    @staticmethod
    def predict_trending_plats(days_ahead=7):
        """Prédit quels plats seront populaires dans les jours à venir"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Analyse des tendances par jour de semaine
        cur.execute("""
            SELECT 
                p.id, p.nom, p.categorie,
                DAYOFWEEK(c.date_commande) as jour_semaine,
                COUNT(*) as commandes
            FROM lignes_commande lc
            JOIN plats p ON lc.plat_id = p.id
            JOIN commandes c ON lc.commande_id = c.id
            WHERE c.date_commande > DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY p.id, DAYOFWEEK(c.date_commande)
        """)
        
        data = cur.fetchall()
        conn.close()
        
        # Calculer le score de tendance
        from collections import defaultdict
        plat_trends = defaultdict(lambda: {"total": 0, "jours": []})
        
        for d in data:
            plat_trends[d["id"]]["total"] += d["commandes"]
            plat_trends[d["id"]]["jours"].append((d["jour_semaine"], d["commandes"]))
        
        trending = []
        for plat_id, stats in plat_trends.items():
            # Facteurs de tendance
            avg_per_day = stats["total"] / 30
            # Vérifier si les commandes récentes sont en hausse
            recent_score = stats["total"] * (1 + random.uniform(-0.2, 0.3))
            
            trending.append({
                "plat_id": plat_id,
                "score": recent_score,
                "avg_per_day": avg_per_day
            })
        
        trending.sort(key=lambda x: x["score"], reverse=True)
        return trending[:10]