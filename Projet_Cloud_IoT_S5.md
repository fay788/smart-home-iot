## Projet de fin de module

Cloud Computing et Internet des Objets (IoT)

S5 — Informatique Appliquée — Année universitaire 2026–2027

Travail en binôme ou en trinôme — Date limite de remise : 20 décembre 2026

## 1. Présentation générale

Ce projet a pour objectif de mettre en pratique les notions étudiées dans le module Cloud Computing et Internet des Objets. Chaque groupe conçoit et réalise une plateforme IoT complète dans laquelle des objets connectés simulés produisent des données et reçoivent des commandes. Ces données transitent par une passerelle, sont transmises à une plateforme locale jouant le rôle d'une infrastructure Cloud, puis sont traitées, stockées, visualisées et exploitées pour piloter des actionneurs.

Aucun matériel physique ni compte Cloud payant n'est nécessaire : les objets sont simulés par des programmes et tous les outils utilisés sont libres et gratuits. Les groupes choisissent librement les protocoles, la base de données et les outils, et justifient ces choix dans le rapport. Ils peuvent proposer d'autres services ou fonctionnalités.

## 2. Objectifs pédagogiques

- Concevoir une chaîne IoT de bout en bout selon une architecture en couches : objets, passerelle, plateforme, application.

- Choisir un ou plusieurs protocoles de communication IoT et justifier ce choix.

- Mettre en Suvre une communication bidirectionnelle : remontée des mesures et envoi de commandes vers des actionneurs.

- Exploiter le traitement en périphérie (edge) au niveau d'une passerelle.

- Traiter, stocker et exploiter des données produites en continu, avec une base de données adaptée.

- Conteneuriser et déployer une architecture multi-services avec Docker Compose.

- Appliquer les mesures de sécurité de base étudiées en cours à une plateforme IoT.


## 3. Architecture de référence

Toutes les solutions respectent l'architecture en couches ci-dessous. Les technologies indiquées sont des exemples : chaque groupe choisit les siennes.

| Couche Rôle Exemples de technologies |
| --- |
| Simuler les capteurs (mesures) et les Objets IoT actionneurs (exécution des commandes, retour Python, Node.js, Java d’état). Collecter les données des objets, appliquer un premier traitement local (filtrage, agrégation, Passerelle (edge) Service Python ou Node.js, Node-RED conversion de protocole) et relayer les commandes. MQTT (Mosquitto, EMQX), CoAP, Transporter les mesures et les commandes Communication HTTP/REST, WebSocket, AMQP entre objets, passerelle et plateforme. (RabbitMQ) Valider les messages, appliquer les règles Plateforme Python, Node.js, Node-RED métier, déclencher alertes et automatisations. Conserver mesures, états, commandes et SQLite, MySQL, PostgreSQL, MongoDB, Stockage événements. InfluxDB Afficher les données et l’historique, présenter Node-RED Dashboard 2.0, application Web, Application les alertes, envoyer des commandes. Grafana (visualisation uniquement) Lancer et relier l’ensemble des services sur un Déploiement Docker, Docker Compose même ordinateur. |

## 4. Sujets proposés

## Sujet 1 — Smart Environment : surveillance et régulation environnementale

Concevoir une plateforme de surveillance et de régulation de plusieurs salles (salles de cours, bureaux ou laboratoires). Des capteurs virtuels mesurent les conditions ambiantes ; la plateforme détecte les situations anormales et commande des équipements de régulation virtuels.

## Fonctionnalités obligatoires

- Simuler au minimum trois salles, chacune avec un identifiant et des caractéristiques propres (occupation, exposition, etc.).

- Générer des mesures de température et d'humidité, ainsi qu'un troisième indicateur au choix (CO simulé, qualité de l'air, luminosité, bruit).

- Simuler au moins un actionneur par salle (ventilation, climatisation ou chauffage) commandé par la plateforme.

- Définir des seuils et un état par salle (« normal / attention / critique ») ; déclencher une alerte en cas de dépassement.

- Mettre en Suvre une règle de régulation automatique (par exemple : CO élevé  ventilation activée, puis désactivée au retour à la normale).

- Afficher les valeurs courantes, l'historique, l'état des actionneurs et les alertes.

## Pistes d'extension

- Comparaison des salles et statistiques par salle et par période.

- Modification des seuils depuis l'interface.

- Commande manuelle des actionneurs avec retour au mode automatique.


Démonstration attendue : provoquer une dégradation simulée dans une salle, observer la réception des mesures, l'alerte, la commande automatique de l'actionneur, le retour à la normale et l'enregistrement des événements.

## Sujet 2 — Smart Home : maison intelligente

Développer une plateforme de supervision et de commande d'une maison intelligente. Les équipements (lampes, chauffage, détecteur de mouvement, porte) sont représentés par des objets virtuels.

## Fonctionnalités obligatoires

- Simuler au minimum quatre équipements ou capteurs : éclairage, température, présence/mouvement et état d'une porte ou fenêtre.

- Développer une interface permettant de consulter l'état des équipements.

- Permettre de commander au moins deux actionneurs virtuels depuis l'interface ; l'état affiché est mis à jour à partir de l'état réellement renvoyé par l'équipement.

- Mettre en Suvre au moins deux scénarios d'automatisation (par exemple : allumer la lumière lors d'une présence ; signaler une ouverture lorsque le système est armé).

- Proposer un mode absence / présence qui modifie le comportement des automatisations.

- Enregistrer les états, les commandes et les événements.

## Pistes d'extension

- Journal des événements avec filtres.

- Gestion d'un état désiré et d'un état rapporté pour chaque équipement (principe du device shadow).

- Statistiques d'utilisation des équipements.

Démonstration attendue : commander un équipement depuis l'interface, suivre la commande jusqu'à l'équipement, constater la modification de son état, puis déclencher un scénario automatique.

## 5. Exigences minimales

- Messages au format JSON contenant au minimum l'identifiant de l'objet, un horodatage et les valeurs.

- Données persistantes : elles ne disparaissent pas au redémarrage des conteneurs.

- Lancement de l'ensemble des services par une seule commande docker compose up.

- Accès authentifiés (aucun accès anonyme) et secrets placés hors du code, dans un fichier .env.

- Gestion d'au moins une erreur (message invalide, service indisponible) sans arrêt du système.

## 6. Livrables attendus

- Code source complet, organisé et raisonnablement commenté.

- Fichier README.md indiquant les prérequis, l'installation, le lancement et les tests.

- Fichier docker-compose.yml, fichiers de configuration associés.

- Schéma d'architecture présentant les composants, les protocoles et les flux de données.

- Rapport technique de 8 à 12 pages, hors annexes.

Le rapport présente : le contexte et le besoin, l'architecture, les choix techniques et leur justification, le format des messages et la convention de nommage, le stockage, les mesures de sécurité, les fonctionnalités supplémentaires réalisées, les captures d'écran, les tests, les difficultés rencontrées et les perspectives d'amélioration.

Date limite de remise : 20 décembre 2026
