from database import get_connection


# ════════════════════════════════
#  AUTH
# ════════════════════════════════
class AuthModel:
    @staticmethod
    def login(username, password):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT u.* FROM utilisateurs u
            WHERE u.username=%s AND u.password=%s
        """, (username, password))
        row = cur.fetchone()
        conn.close()
        return row

    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT u.* FROM utilisateurs u""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(username, password, role, employe_id=None):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO utilisateurs (username,password,role) VALUES (%s,%s,%s)",
                    (username, password, role))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(uid):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM utilisateurs WHERE id=%s", (uid,))
        conn.commit()
        conn.close()


# ════════════════════════════════
#  PLATS
# ════════════════════════════════
class PlatModel:
    @staticmethod
    def get_all(search=""):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        if search:
            cur.execute("SELECT * FROM plats WHERE nom LIKE %s ORDER BY categorie, nom", (f"%{search}%",))
        else:
            cur.execute("SELECT * FROM plats ORDER BY categorie, nom")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(nom, prix, categorie):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO plats (nom, prix, categorie) VALUES (%s, %s, %s)", (nom, prix, categorie))
        conn.commit()
        conn.close()

    @staticmethod
    def update(id, nom, prix, categorie, disponible):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE plats SET nom=%s, prix=%s, categorie=%s, disponible=%s WHERE id=%s",
                    (nom, prix, categorie, disponible, id))
        conn.commit()
        conn.close()

    @staticmethod
    def set_preparation(id, en_preparation):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE plats SET en_preparation=%s WHERE id=%s", (en_preparation, id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM plats WHERE id=%s", (id,))
        conn.commit()
        conn.close()


# ════════════════════════════════
#  CLIENTS
# ════════════════════════════════
class ClientModel:
    @staticmethod
    def get_all(search=""):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        if search:
            cur.execute("""SELECT * FROM clients
                           WHERE nom LIKE %s OR prenom LIKE %s OR telephone LIKE %s ORDER BY nom""",
                        (f"%{search}%", f"%{search}%", f"%{search}%"))
        else:
            cur.execute("SELECT * FROM clients ORDER BY nom")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(nom, prenom, telephone, email, adresse):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO clients (nom, prenom, telephone, email, adresse) VALUES (%s,%s,%s,%s,%s)",
                    (nom, prenom, telephone, email, adresse))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return new_id

    @staticmethod
    def update(id, nom, prenom, telephone, email, adresse):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE clients SET nom=%s, prenom=%s, telephone=%s, email=%s, adresse=%s WHERE id=%s",
                    (nom, prenom, telephone, email, adresse, id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM clients WHERE id=%s", (id,))
        conn.commit()
        conn.close()


# ════════════════════════════════
#  COMMANDES
# ════════════════════════════════
class CommandeModel:
    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                       CONCAT(IFNULL(e.prenom,''),' ',IFNULL(e.nom,'')) AS serveur_nom
                       FROM commandes c JOIN clients cl ON c.client_id=cl.id
                       LEFT JOIN employes e ON c.serveur_id=e.id
                       ORDER BY c.date_commande DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_pending():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
                       FROM commandes c JOIN clients cl ON c.client_id=cl.id
                       WHERE c.statut IN ('en_attente','en_cours')
                       ORDER BY c.date_commande DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_ready_orders():
        """Récupère les commandes prêtes à être servies (pour le serveur)"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   r.table_numero
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            LEFT JOIN reservations r ON r.client_id = c.client_id 
                AND DATE(r.date_reservation) = DATE(c.date_commande)
            WHERE c.statut = 'prete'
            ORDER BY c.date_commande ASC
        """)
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def mark_as_delivered(commande_id):
        """Marque une commande comme livrée au client"""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE commandes SET statut = 'terminee' WHERE id = %s", (commande_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def create(client_id, serveur_id=None):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO commandes (client_id, serveur_id) VALUES (%s, %s)", (client_id, serveur_id))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return new_id

    @staticmethod
    def create_with_multiple_plats(client_id, plats_list):
        """Crée une commande avec plusieurs plats d'un coup"""
        conn = get_connection()
        cur = conn.cursor()
        
        # Créer la commande
        cur.execute("INSERT INTO commandes (client_id, statut) VALUES (%s, 'en_attente')", (client_id,))
        commande_id = cur.lastrowid
        
        # Ajouter tous les plats
        total = 0
        for plat in plats_list:
            cur.execute("""
                INSERT INTO lignes_commande (commande_id, plat_id, quantite, prix_unitaire) 
                VALUES (%s, %s, %s, %s)
            """, (commande_id, plat["plat_id"], plat["quantite"], plat["prix"]))
            total += plat["quantite"] * plat["prix"]
        
        # Mettre à jour le total
        cur.execute("UPDATE commandes SET total = %s WHERE id = %s", (total, commande_id))
        
        conn.commit()
        conn.close()
        return commande_id

    @staticmethod
    def assign_serveur(commande_id, serveur_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE commandes SET serveur_id=%s WHERE id=%s", (serveur_id, commande_id))
        conn.commit()
        conn.close()

    @staticmethod
    def add_ligne(commande_id, plat_id, quantite, prix_unitaire):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO lignes_commande (commande_id, plat_id, quantite, prix_unitaire) VALUES (%s,%s,%s,%s)",
                    (commande_id, plat_id, quantite, prix_unitaire))
        cur.execute("""UPDATE commandes SET total=(
                        SELECT SUM(quantite*prix_unitaire) FROM lignes_commande WHERE commande_id=%s
                       ) WHERE id=%s""", (commande_id, commande_id))
        conn.commit()
        conn.close()

    @staticmethod
    def get_lignes(commande_id):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT lc.*, p.nom AS plat_nom FROM lignes_commande lc
                       JOIN plats p ON lc.plat_id=p.id WHERE lc.commande_id=%s""", (commande_id,))
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def update_statut(id, statut):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE commandes SET statut=%s WHERE id=%s", (statut, id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM commandes WHERE id=%s", (id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_commande_with_livraison(commande_id):
        """Récupère une commande avec ses informations de livraison"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom, cl.adresse,
                   l.id AS livraison_id, l.adresse AS livraison_adresse, l.statut AS livraison_statut
            FROM commandes c 
            JOIN clients cl ON c.client_id = cl.id
            LEFT JOIN livraisons l ON l.commande_id = c.id
            WHERE c.id = %s
        """, (commande_id,))
        row = cur.fetchone()
        conn.close()
        return row


# ════════════════════════════════
#  PAIEMENTS
# ════════════════════════════════
class PaiementModel:
    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT p.*, c.total AS commande_total,
                       CONCAT(cl.prenom,' ',cl.nom) AS client_nom
                       FROM paiements p JOIN commandes c ON p.commande_id=c.id
                       JOIN clients cl ON c.client_id=cl.id ORDER BY p.date_paiement DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(commande_id, montant, mode):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO paiements (commande_id, montant, mode) VALUES (%s,%s,%s)",
                    (commande_id, montant, mode))
        cur.execute("UPDATE commandes SET statut='terminee' WHERE id=%s", (commande_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_unpaid_commandes():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT c.id, c.total, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
                       FROM commandes c JOIN clients cl ON c.client_id=cl.id
                       WHERE c.id NOT IN (SELECT commande_id FROM paiements)
                       AND c.statut != 'annulee' ORDER BY c.date_commande DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows


# ════════════════════════════════
#  EMPLOYES
# ════════════════════════════════
class EmployeModel:
    @staticmethod
    def get_all(search=""):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        if search:
            cur.execute("SELECT * FROM employes WHERE nom LIKE %s OR prenom LIKE %s OR role LIKE %s ORDER BY nom",
                        (f"%{search}%", f"%{search}%", f"%{search}%"))
        else:
            cur.execute("SELECT * FROM employes ORDER BY nom")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(nom, prenom, role, salaire, telephone):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO employes (nom, prenom, role, salaire, telephone) VALUES (%s,%s,%s,%s,%s)",
                    (nom, prenom, role, salaire, telephone))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return new_id

    @staticmethod
    def update(id, nom, prenom, role, salaire, telephone):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE employes SET nom=%s, prenom=%s, role=%s, salaire=%s, telephone=%s WHERE id=%s",
                    (nom, prenom, role, salaire, telephone, id))
        conn.commit()
        conn.close()

    @staticmethod
    def set_disponible(id, disponible):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE employes SET disponible=%s WHERE id=%s", (disponible, id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM employes WHERE id=%s", (id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_livreurs():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM employes WHERE role='livreur' ORDER BY nom")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_livreurs_disponibles():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM employes WHERE role='livreur' AND disponible=1 ORDER BY nom")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_serveurs():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM employes WHERE role='serveur' ORDER BY nom")
        rows = cur.fetchall()
        conn.close()
        return rows


# ════════════════════════════════
#  LIVRAISONS
# ════════════════════════════════
class LivraisonModel:
    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT l.*, c.total,
                       CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                       CONCAT(IFNULL(e.prenom,''),' ',IFNULL(e.nom,'')) AS livreur_nom
                       FROM livraisons l JOIN commandes c ON l.commande_id=c.id
                       JOIN clients cl ON c.client_id=cl.id
                       LEFT JOIN employes e ON l.livreur_id=e.id ORDER BY l.id DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_for_livreur(livreur_id):
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT l.*, c.total,
                   CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                    cl.telephone as client_telephone
            FROM livraisons l 
            JOIN commandes c ON l.commande_id = c.id
            JOIN clients cl ON c.client_id = cl.id
            WHERE l.livreur_id = %s 
            AND l.statut NOT IN ('livree', 'rejetee')
            ORDER BY l.id DESC
        """, (livreur_id,))
        rows = cur.fetchall()
        conn.close()
        return rows


    @staticmethod
    def add(commande_id, adresse, livreur_id):
        conn = get_connection()
        cur = conn.cursor()
        statut = "proposee" if livreur_id else "en_attente"
        cur.execute("INSERT INTO livraisons (commande_id, adresse, livreur_id, statut) VALUES (%s,%s,%s,%s)",
                    (commande_id, adresse, livreur_id if livreur_id else None, statut))
        cur.execute("UPDATE commandes SET statut='en_cours' WHERE id=%s", (commande_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def assign_livreur(livraison_id, livreur_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE livraisons SET livreur_id=%s, statut='proposee' WHERE id=%s",
                    (livreur_id, livraison_id))
        conn.commit()
        conn.close()

    @staticmethod
    def update_statut(id, statut):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE livraisons SET statut=%s WHERE id=%s", (statut, id))
        if statut == "livree":
            cur.execute("""UPDATE commandes SET statut='livree'
                           WHERE id=(SELECT commande_id FROM livraisons WHERE id=%s)""", (id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_rejected():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT l.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom
                       FROM livraisons l JOIN commandes c ON l.commande_id=c.id
                       JOIN clients cl ON c.client_id=cl.id
                       WHERE l.statut='rejetee' ORDER BY l.id DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows


# ════════════════════════════════
#  RESERVATIONS
# ════════════════════════════════
class ReservationModel:
    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT r.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom, cl.telephone
                       FROM reservations r JOIN clients cl ON r.client_id=cl.id
                       ORDER BY r.date_reservation DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def get_pending():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT r.*, CONCAT(cl.prenom,' ',cl.nom) AS client_nom, cl.telephone
                       FROM reservations r JOIN clients cl ON r.client_id=cl.id
                       WHERE r.statut='en_attente'
                       ORDER BY r.date_reservation DESC""")
        rows = cur.fetchall()
        conn.close()
        return rows

    @staticmethod
    def add(client_id, date_reservation, nb_personnes, table_numero, notes):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""INSERT INTO reservations (client_id, date_reservation, nb_personnes, table_numero, notes)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (client_id, date_reservation, nb_personnes, table_numero, notes))
        conn.commit()
        conn.close()

    @staticmethod
    def update_statut(id, statut):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE reservations SET statut=%s WHERE id=%s", (statut, id))
        conn.commit()
        conn.close()

    @staticmethod
    def update_rating(id, rating):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE reservations SET rating=%s WHERE id=%s", (rating, id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete(id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM reservations WHERE id=%s", (id,))
        conn.commit()
        conn.close()


# ════════════════════════════════
#  STATS
# ════════════════════════════════
class StatsModel:
    @staticmethod
    def get_dashboard():
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        stats = {}
        cur.execute("SELECT COUNT(*) AS total FROM clients")
        stats["clients"] = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) AS total FROM commandes WHERE statut='en_cours'")
        stats["commandes_en_cours"] = cur.fetchone()["total"]
        cur.execute("SELECT COALESCE(SUM(montant),0) AS total FROM paiements")
        stats["chiffre_affaires"] = float(cur.fetchone()["total"])
        cur.execute("SELECT COUNT(*) AS total FROM reservations WHERE statut='en_attente'")
        stats["reservations_en_attente"] = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) AS total FROM employes")
        stats["employes"] = cur.fetchone()["total"]
        cur.execute("""SELECT p.nom, SUM(lc.quantite) AS vendu
                       FROM lignes_commande lc JOIN plats p ON lc.plat_id=p.id
                       GROUP BY p.id ORDER BY vendu DESC LIMIT 5""")
        stats["top_plats"] = cur.fetchall()
        conn.close()
        return stats
    

# ════════════════════════════════
#  CLIENT INVITE - AUTO REGISTRATION
# ════════════════════════════════
class ClientInviteModel:
    @staticmethod
    def create_client_account(nom, prenom, telephone, email="", adresse=""):
        """Crée un client et automatiquement un compte utilisateur client"""
        conn = get_connection()
        cur = conn.cursor()
        
        # Créer le client
        cur.execute("""
            INSERT INTO clients (nom, prenom, telephone, email, adresse) 
            VALUES (%s, %s, %s, %s, %s)
        """, (nom, prenom, telephone, email, adresse))
        client_id = cur.lastrowid
        
        # Créer un compte utilisateur pour le client
        username = f"{prenom.lower()}.{nom.lower()}".replace(" ", "")
        password = telephone if telephone else "client123"
        
        cur.execute("""
            INSERT INTO utilisateurs (username, password, role) 
            VALUES (%s, %s, %s)
        """, (username, password, "client"))
        
        conn.commit()
        conn.close()
        return client_id
    
    @staticmethod
    def get_client_orders(client_id):
        """Récupère toutes les commandes d'un client"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, 
                   CONCAT(cl.prenom,' ',cl.nom) AS client_nom,
                   (SELECT COUNT(*) FROM paiements WHERE commande_id=c.id) AS est_paye
            FROM commandes c 
            JOIN clients cl ON c.client_id=cl.id
            WHERE c.client_id=%s
            ORDER BY c.date_commande DESC
        """, (client_id,))
        rows = cur.fetchall()
        conn.close()
        return rows
    
    @staticmethod
    def get_client_reservations(client_id):
        """Récupère toutes les réservations d'un client"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT * FROM reservations 
            WHERE client_id=%s
            ORDER BY date_reservation DESC
        """, (client_id,))
        rows = cur.fetchall()
        conn.close()
        return rows
    
    @staticmethod
    def get_client_deliveries(client_id):
        """Récupère toutes les livraisons d'un client"""
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT l.*, 
                   CONCAT(IFNULL(e.prenom,''),' ',IFNULL(e.nom,'')) AS livreur_nom,
                   c.total
            FROM livraisons l 
            JOIN commandes c ON l.commande_id=c.id
            LEFT JOIN employes e ON l.livreur_id=e.id
            WHERE c.client_id=%s
            ORDER BY l.id DESC
        """, (client_id,))
        rows = cur.fetchall()
        conn.close()
        return rows