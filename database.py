import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",       
    "database": "restaurant_db"
}

def get_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        raise ConnectionError(f"Erreur de connexion MySQL : {e}")

def initialize_database():
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"]
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE {DB_CONFIG['database']}")

        # Table employes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS employes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                prenom VARCHAR(100) NOT NULL,
                role ENUM('serveur','chef','livreur','manager','caissier') NOT NULL,
                salaire DECIMAL(10,2) NOT NULL,
                telephone VARCHAR(20),
                disponible TINYINT(1) DEFAULT 1,
                date_embauche DATE DEFAULT (CURRENT_DATE)
            )
        """)

        # Table utilisateurs - AVEC rôle client inclus
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS utilisateurs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role ENUM('admin','chef','livreur','serveur','client','caissier','manager') NOT NULL
            )
        """)

        # Table plats
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plats (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(150) NOT NULL,
                prix DECIMAL(10,2) NOT NULL,
                categorie ENUM('entree','plat_principal','dessert','boisson') NOT NULL,
                disponible TINYINT(1) DEFAULT 1,
                en_preparation TINYINT(1) DEFAULT 0
            )
        """)

        # Table clients
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                prenom VARCHAR(100) NOT NULL,
                telephone VARCHAR(20),
                email VARCHAR(150),
                adresse TEXT
            )
        """)

        # Table commandes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commandes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                client_id INT NOT NULL,
                serveur_id INT,
                date_commande DATETIME DEFAULT CURRENT_TIMESTAMP,
                statut ENUM('en_attente','en_cours','prete','terminee','livree','annulee') DEFAULT 'en_attente',
                total DECIMAL(10,2) DEFAULT 0.00,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
                FOREIGN KEY (serveur_id) REFERENCES employes(id) ON DELETE SET NULL
            )
        """)

        # Table lignes_commande
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS lignes_commande (
                id INT AUTO_INCREMENT PRIMARY KEY,
                commande_id INT NOT NULL,
                plat_id INT NOT NULL,
                quantite INT NOT NULL DEFAULT 1,
                prix_unitaire DECIMAL(10,2) NOT NULL,
                FOREIGN KEY (commande_id) REFERENCES commandes(id) ON DELETE CASCADE,
                FOREIGN KEY (plat_id) REFERENCES plats(id)
            )
        """)

        # Table paiements
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS paiements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                commande_id INT NOT NULL UNIQUE,
                montant DECIMAL(10,2) NOT NULL,
                mode ENUM('cash','carte','virement') DEFAULT 'cash',
                date_paiement DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (commande_id) REFERENCES commandes(id) ON DELETE CASCADE
            )
        """)

        # Table livraisons
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS livraisons (
                id INT AUTO_INCREMENT PRIMARY KEY,
                commande_id INT NOT NULL,
                adresse TEXT NOT NULL,
                livreur_id INT,
                statut ENUM('en_attente','proposee','acceptee','en_cours','livree','rejetee') DEFAULT 'en_attente',
                date_livraison DATETIME,
                FOREIGN KEY (commande_id) REFERENCES commandes(id) ON DELETE CASCADE,
                FOREIGN KEY (livreur_id) REFERENCES employes(id)
            )
        """)

        # Table reservations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                client_id INT NOT NULL,
                date_reservation DATETIME NOT NULL,
                nb_personnes INT NOT NULL DEFAULT 1,
                table_numero INT,
                statut ENUM('confirmee','annulee','en_attente') DEFAULT 'en_attente',
                notes TEXT,
                rating INT DEFAULT 0,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
            )
        """)

        conn.commit()

        # Seed default admin if not exists
        cursor.execute("SELECT COUNT(*) FROM utilisateurs WHERE username='admin'")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO utilisateurs (username, password, role) VALUES (%s,%s,%s)",
                ("admin", "admin123", "admin")
            )
            conn.commit()

        # Seed default client test if not exists
        cursor.execute("SELECT COUNT(*) FROM utilisateurs WHERE username='client.test'")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO utilisateurs (username, password, role) VALUES (%s,%s,%s)",
                ("client.test", "client123", "client")
            )
            conn.commit()

        cursor.close()
        conn.close()
        print("✅ Base de données initialisée avec succès.")
    except Error as e:
        raise RuntimeError(f"Erreur initialisation DB : {e}")