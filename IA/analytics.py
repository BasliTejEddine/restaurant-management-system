# ia/analytics.py
from database import get_connection
from datetime import datetime, timedelta

class SalesAnalytics:
    """Analyses avancées des ventes"""
    
    @staticmethod
    def get_customer_segmentation():
        """Segmente les clients par comportement d'achat"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        cur.execute("""
            SELECT 
                c.id,
                CONCAT(c.prenom, ' ', c.nom) as client_name,
                COUNT(DISTINCT cmd.id) as total_commandes,
                SUM(cmd.total) as total_depense,
                AVG(cmd.total) as panier_moyen,
                MAX(cmd.date_commande) as derniere_commande
            FROM clients c
            LEFT JOIN commandes cmd ON c.id = cmd.client_id
            GROUP BY c.id
            HAVING total_commandes > 0
        """)
        
        clients = cur.fetchall()
        conn.close()
        
        segmentation = {
            "vip": [],        # >500 DT ou >10 commandes
            "fidele": [],     # 200-500 DT ou 5-10 commandes
            "occasionnel": [], # 50-200 DT ou 2-4 commandes
            "nouveau": []     # <50 DT ou 1 commande récente
        }
        
        for c in clients:
            if c["total_depense"] > 500 or c["total_commandes"] > 10:
                segmentation["vip"].append(c)
            elif c["total_depense"] > 200 or c["total_commandes"] > 5:
                segmentation["fidele"].append(c)
            elif c["total_depense"] > 50 or c["total_commandes"] > 1:
                segmentation["occasionnel"].append(c)
            else:
                segmentation["nouveau"].append(c)
        
        return segmentation
    
    @staticmethod
    def detect_anomalies():
        """Détecte des anomalies dans les ventes (baisse soudaine, etc.)"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        
        # Ventes des 7 derniers jours
        cur.execute("""
            SELECT 
                DATE(date_commande) as date,
                SUM(total) as total
            FROM commandes
            WHERE date_commande > DATE_SUB(NOW(), INTERVAL 14 DAY)
            GROUP BY DATE(date_commande)
            ORDER BY date DESC
        """)
        
        recent_sales = cur.fetchall()
        conn.close()
        
        if len(recent_sales) < 7:
            return []
        
        # Calculer la moyenne mobile
        avg_last_week = sum(float(s["total"]) for s in recent_sales[:7]) / 7
        avg_prev_week = sum(float(s["total"]) for s in recent_sales[7:14]) / 7
        
        anomalies = []
        
        if avg_last_week < avg_prev_week * 0.7:  # Baisse de 30%
            anomalies.append({
                "type": "sales_drop",
                "severity": "high",
                "message": f"⚠️ Baisse significative des ventes cette semaine !\nMoyenne hebdo: {avg_last_week:.2f} DT vs {avg_prev_week:.2f} DT",
                "suggestion": "Vérifiez: disponibilité des plats, qualité du service, promotions actives"
            })
        elif avg_last_week > avg_prev_week * 1.3:  # Hausse de 30%
            anomalies.append({
                "type": "sales_spike",
                "severity": "medium",
                "message": f"📈 Forte hausse des ventes cette semaine !\nMoyenne hebdo: {avg_last_week:.2f} DT vs {avg_prev_week:.2f} DT",
                "suggestion": "Assurez-vous d'avoir assez de stock pour répondre à la demande"
            })
        
        return anomalies