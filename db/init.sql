-- Utilisation de la base créée par Docker Compose
USE smarthome_db;

-- 1. Table des mesures des capteurs (température, luminosité, mouvement, porte)
CREATE TABLE IF NOT EXISTS mesures (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    capteur_id VARCHAR(50) NOT NULL,
    piece VARCHAR(50) NOT NULL,
    type_mesure VARCHAR(30) NOT NULL,
    valeur_num DOUBLE NULL,
    valeur_texte VARCHAR(50) NULL,
    unite VARCHAR(15) NULL,
    horodatage_objet DATETIME NOT NULL,
    date_insertion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_capteur_date (capteur_id, horodatage_objet),
    INDEX idx_type_date (type_mesure, horodatage_objet)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Table des commandes et états réels des actionneurs (Device Shadow)
CREATE TABLE IF NOT EXISTS etats_actionneurs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    actionneur_id VARCHAR(50) NOT NULL,
    piece VARCHAR(50) NOT NULL,
    type_action ENUM('COMMANDE', 'ETAT_RAPPORTE') NOT NULL,
    etat VARCHAR(30) NOT NULL,
    source_declenchement VARCHAR(50) DEFAULT 'AUTO',
    horodatage DATETIME NOT NULL,
    date_insertion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_actionneur_date (actionneur_id, horodatage)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Table des événements système et alertes de sécurité
CREATE TABLE IF NOT EXISTS evenements (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    niveau ENUM('INFO', 'ATTENTION', 'CRITIQUE') NOT NULL,
    categorie VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    mode_maison VARCHAR(20) NOT NULL,
    acquitte BOOLEAN DEFAULT FALSE,
    horodatage TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_niveau_date (niveau, horodatage)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insertion d'un événement initial pour tracer le démarrage du système
INSERT INTO evenements (niveau, categorie, message, mode_maison)
VALUES ('INFO', 'SYSTEME', 'Initialisation de la base de données Smart Home réussie.', 'PRESENCE');