# Restaurant Manager - Guide de Configuration

## Prérequis

- Python 3.8+
- MySQL 5.7+ ou MariaDB 10.3+
- Packages Python:
  - `customtkinter`
  - `mysql-connector-python`

## Installation

### 1. Installer les dépendances Python

```bash
pip install customtkinter mysql-connector-python
```

### 2. Configurer MySQL

Assurez-vous que MySQL est installé et en cours d'exécution.

**Windows:**
```bash
# Vérifier le statut du service MySQL
sc query MySQL80

# Ou démarrer le service
net start MySQL80
```

**Linux:**
```bash
sudo systemctl status mysql
sudo systemctl start mysql
```

**macOS:**
```bash
brew services list
brew services start mysql-server
```

### 3. Configurer les identifiants MySQL

Éditer `database.py` et modifier les configurations:

```python
DB_CONFIG = {
    "host": "localhost",        # Adresse du serveur MySQL
    "user": "root",             # Nom d'utilisateur MySQL
    "password": "",             # Mot de passe MySQL
    "database": "restaurant_db" # Nom de la base de données
}
```

## Démarrage de l'Application

**Méthode 1 - Script de démarrage (recommandé):**
```bash
python start.py
```

**Méthode 2 - Directement:**
```bash
python main.py
```

## Authentification Initiale

**Compte par défaut:**
- Nom d'utilisateur: `admin`
- Mot de passe: `admin123`
- Rôle: `admin`

## Structure des Rôles

1. **Admin** - Accès complet à toutes les fonctionnalités
2. **Chef** - Gestion de la cuisine et des plats en préparation
3. **Serveur** - Gestion des commandes et réservations
4. **Livreur** - Gestion des livraisons
5. **Client** - Interface client invité
6. **Caissier** - Interface Caissier

## Dépannage

### "Erreur de connexion MySQL"
- Vérifier que MySQL est en cours d'exécution
- Vérifier les identifiants dans `database.py`
- Créer un utilisateur MySQL si nécessaire

### "Module non trouvé"
```bash
pip install --upgrade customtkinter mysql-connector-python
```

### "Erreur de base de données"
Ensuite le script d'initialisation, créer l'utilisateur MySQL:
```sql
CREATE USER 'root'@'localhost' IDENTIFIED BY '';
GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost';
FLUSH PRIVILEGES;
```

## Fonctionnalités Principales

### Espaces Disponibles

- **Dashboard** - Statistiques et KPIs
- **Gestion des plats** - CRUD avec filtres et tri
- **Gestion des clients** - Création et gestion
- **Gestion des commandes** - Création multi-lignes
- **Gestion des paiements** - Enregistrement des paiements
- **Gestion des factures** - Téléchargement et export
- **Gestion des employés** - Gestion du personnel
- **Gestion des livraisons** - Suivi des livraisons
- **Gestion des réservations** - Réservation avec notation étoile
- **Gestion des utilisateurs** - Création de comptes
- **Espace Chef** - Suivi en temps réel des plats
- **Espace Livreur** - Gestion des livraisons
- **Espace Serveur** - Traitement des commandes
- **Espace Client** - Réservation, commande, livraison
- **Espace Caissier** - Paiement

## Support

Pour toute question ou problème, veuillez consulter les logs de l'application ou relancer le script `start.py` pour voir les détails des erreurs.
