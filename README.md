# Smart Home IoT

Plateforme de supervision et de commande d'une maison intelligente, entièrement conteneurisée (Docker Compose). Des objets simulés publient leurs mesures en MQTT ; Node-RED valide les messages, applique les automatisations, stocke tout dans MariaDB et affiche un tableau de bord.

## Architecture

```mermaid
flowchart LR
    subgraph Objets["Objets + passerelle (simulator)"]
        S["Capteurs : température, lux, PIR, porte"]
        A["Actionneurs : lampe, chauffage, alarme"]
        G["Edge : lissage + filtrage"]
    end
    B(("Mosquitto<br/>MQTT, auth + ACL"))
    subgraph NR["Node-RED"]
        V["Validation & filtrage"]
        R["Automatisations<br/>mode PRESENCE / ABSENCE"]
        D["Dashboard 2.0"]
    end
    DB[("MariaDB<br/>mesures, états, événements")]

    S --> G --> B
    B -- "capteur/*, actionneur/*/etat" --> V --> DB
    B --> R
    R -- "actionneur/*/commande" --> B
    D -- "commandes manuelles" --> B
    B -- "commande" --> A
    A -- "état rapporté (retain)" --> B
    B --> D
    R --> DB
```

| Service | Image | Rôle | Port |
|---|---|---|---|
| `broker` | eclipse-mosquitto:2 | Bus MQTT, authentification + ACL, persistance | 1883 (localhost) |
| `db` | mariadb:10.11 | Stockage (volume `db_data`), aucun port publié | - |
| `nodered` | build `./nodered` | Validation, automatisations, dashboard | 1880 |
| `simulator` | build `./simulator` | Objets simulés + passerelle edge | - |
| `grafana` | grafana/grafana:11.4.0 | Visualisation historique (source MariaDB) | 3000 |

## Prérequis

Docker et Docker Compose v2.

## Installation et lancement

1. Créer le fichier d'environnement et choisir des mots de passe :
   ```bash
   cp .env.example .env
   ```
2. **Comptes MQTT.** Les mots de passe `MQTT_PASS_*` du `.env` doivent correspondre au fichier `mosquitto/config/passwd`. Pour le (re)générer :
   ```bash
   docker run --rm -v "$PWD/mosquitto/config:/c" eclipse-mosquitto:2 sh -c \
     "mosquitto_passwd -b -c /c/passwd iot_device 'MOT_DE_PASSE_SIMULATEUR' && \
      mosquitto_passwd -b /c/passwd nodered_plat 'MOT_DE_PASSE_NODERED'"
   ```
3. Lancer :
   ```bash
   docker compose up -d --build
   docker compose ps
   docker compose logs -f
   ```

Accès (identifiant et mot de passe : `NODERED_ADMIN_USER` / `NODERED_ADMIN_PASSWORD` du `.env`) :

- Éditeur Node-RED : http://localhost:1880
- Dashboard : http://localhost:1880/dashboard/smart-home
- Grafana : http://localhost:3000 (`GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` du `.env`, source `MariaDB SmartHome` préconfigurée)

Les flows sont importés au premier démarrage. Pour appliquer la version du dépôt après modification, sans supprimer les données MariaDB ni les volumes :

```powershell
$env:FORCE_FLOWS = "1"
docker compose up -d --build nodered
Remove-Item Env:\FORCE_FLOWS
```

Cette opération remplace `flows.json` dans Node-RED : sauvegardez d'abord les éventuelles modifications faites dans l'éditeur.

## Sécurité

- Broker : `allow_anonymous false`, deux comptes (`iot_device`, `nodered_plat`), droits par compte dans `mosquitto/config/acl.conf` (le simulateur ne peut pas publier de commandes, Node-RED ne publie que des commandes).
- Secrets uniquement dans `.env` (ignoré par git). Node-RED reçoit ses identifiants MQTT/MariaDB par variables d'environnement : `gen-creds.js` génère `flows_cred.json` au démarrage, rien n'est écrit dans `flows.json` ni dans l'image.
- Éditeur et dashboard protégés par mot de passe ; MariaDB non exposée ; broker publié uniquement sur `127.0.0.1`.
- Requêtes SQL paramétrées (`?`) partout.

## Format des messages et topics

Tous les messages sont en JSON avec identifiant, horodatage UTC et valeurs.

| Topic | Producteur | Exemple |
|---|---|---|
| `maison/<pièce>/capteur/<id>` | capteur | `{"capteur_id":"temp_01","piece":"salon","type":"temperature","valeur":21.4,"unite":"°C","ts":"2026-12-04T12:00:00Z"}` |
| `maison/entree/capteur/door_01` + `pir_01` | simulateur | `passage_id` commun ; le PIR fournit `direction: "ENTREE"` ou `"SORTIE"` |
| `maison/systeme/occupation` (retain) | simulateur | `{"type":"occupation","occupants":2}` |
| `maison/<pièce>/actionneur/<id>/commande` | Node-RED, dashboard | `{"etat":"ON","source":"DASHBOARD"}` |
| `maison/<pièce>/actionneur/<id>/etat` (retain) | actionneur | `{"actionneur_id":"lampe_salon","piece":"salon","etat":"ON","source":"DASHBOARD","ts":"..."}` |
| `maison/systeme/passerelle/statut` (retain, Last Will) | passerelle | `{"passerelle_id":"passerelle_edge_01","statut":"ONLINE","ts":"..."}` |

Capteurs : `temp_01`, `lux_01` (salon), `pir_01`, `door_01` (entrée). Actionneurs : `lampe_salon`, `chauffage_salon`, `alarme_maison`.

## Fonctionnement

- **Commande et état rapporté (device shadow)** : un clic sur le dashboard publie une commande ; l'actionneur l'exécute (délai simulé 1 s) et publie son état réel. Les interrupteurs n'affichent que l'état rapporté. Le tableau « Device Shadow » compare désiré et rapporté ; le dashboard affiche aussi le mode automatique et le nombre d'occupants. Les automatismes évitent de republier un état déjà confirmé.
- **Occupation automatique** : il n'y a pas de sélection manuelle Présence/Absence. Le simulateur associe une ouverture de porte et une détection PIR avec un identifiant et une direction de passage. La porte reste ouverte 2 secondes pour que l'état soit visible sur le dashboard. Le compteur est conservé dans le volume `simulator_data` et publié sur `maison/systeme/occupation` en MQTT retained, afin que Node-RED se resynchronise au démarrage et après chaque passage.
- **Scénario de démonstration déterministe** : activez temporairement `SIM_DEMO_MODE=1` pour vider la maison, afficher l'absence pendant 35 secondes, simuler une intrusion PIR, faire entrer deux occupants, afficher la présence pendant 30 secondes, puis les faire sortir. Le scénario recommence et n'ajoute aucun bouton de mode manuel. Revenez à `SIM_DEMO_MODE=0` après la présentation.
- **Scénarios** :
  1. *Maison occupée* : une entrée confirmée par la porte et le PIR allume la lampe, désarme l'alarme et active les seuils confort du thermostat.
  2. *Maison vide* : la sortie du dernier occupant éteint la lampe, arme l'alarme et active les seuils éco du thermostat.
  3. *Intrusion* : mouvement PIR sans passage confirmé ou porte ouverte sans PIR lorsque la maison est vide ; alerte CRITIQUE (au plus une toutes les 30 s).
- **Edge (simulateur)** : moyenne glissante sur 3 mesures, publication uniquement sur variation (0,1 °C, 10 lux) ou toutes les 30 s.
- **Gestion d'erreurs** : JSON invalide, champs manquants, valeur aberrante, passerelle hors ligne, base indisponible : le système continue, les erreurs sont journalisées (table `evenements` ou journal Node-RED).
- **Stockage** : `mesures`, `etats_actionneurs` (commandes et états rapportés), `evenements`. Journal du dashboard filtrable par niveau.

## Démonstration et tests

Dans les commandes ci-dessous, remplacer `MDP_SIM` par le mot de passe du compte `iot_device`.

Pour activer le scénario déterministe dans PowerShell sans modifier `.env` :

```powershell
$env:SIM_DEMO_MODE = "1"
$env:FORCE_FLOWS = "1"
docker compose up -d --build nodered simulator
Remove-Item Env:\SIM_DEMO_MODE
Remove-Item Env:\FORCE_FLOWS
docker compose logs -f simulator nodered
```

Le scénario se répète jusqu'à l'arrêt du simulateur. Pour revenir au fonctionnement aléatoire normal, exécuter `docker compose up -d simulator` après avoir retiré les variables PowerShell.

```bash
# 1. Commande depuis le dashboard : voir le tableau Device Shadow passer de EN ATTENTE à SYNCHRONISÉ

# 2. Les entrées/sorties sont simulées automatiquement. Observer le compteur et les commandes :
docker compose logs -f simulator nodered

# 3. En mode normal, attendre que le dashboard indique « Mode ABSENCE », puis simuler une intrusion sans passage confirmé
docker compose exec broker mosquitto_pub -u iot_device -P MDP_SIM -t maison/entree/capteur/pir_01 \
  -m '{"capteur_id":"pir_01","piece":"entree","type":"mouvement","valeur":1,"etat":"DETECTE","ts":"2026-12-04T12:00:00Z"}'

# 4. Message invalide (rejeté et journalisé) et valeur aberrante
docker compose exec broker mosquitto_pub -u iot_device -P MDP_SIM -t maison/salon/capteur/temp_01 -m 'pas du json'
docker compose exec broker mosquitto_pub -u iot_device -P MDP_SIM -t maison/salon/capteur/temp_01 \
  -m '{"capteur_id":"temp_01","piece":"salon","type":"temperature","valeur":999,"unite":"°C"}'

# 5. Panne de la passerelle (Last Will / OFFLINE) puis reprise (les états sont relus)
docker compose stop simulator && docker compose start simulator

# 6. Sécurité : connexion anonyme refusée
docker compose exec broker mosquitto_sub -t 'maison/#' -C 1 -W 3     # -> Connection Refused: not authorised

# 7. Persistance : les données survivent à un redémarrage
docker compose restart && docker compose exec db sh -c 'mariadb -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE" -e "SELECT COUNT(*) FROM mesures"'

# 8. Base indisponible : le reste de la plateforme continue (erreur dans le journal Node-RED)
docker compose stop db && docker compose start db
```

## Réinitialisation complète

```bash
docker compose down -v
docker compose up -d --build
```

## Limites connues et perspectives

- Le sens entrée/sortie est généré par le simulateur. Un seul PIR et un contact de porte réel ne suffisent pas à déterminer le sens ; une installation réelle nécessite deux PIR directionnels ou un capteur de passage dédié.

- Les mesures reçues pendant une panne de MariaDB ne sont pas mises en tampon.
- La table `mesures` grandit sans purge (prévoir une rétention ou une agrégation).
- Pas de TLS (réseau Docker privé) ; en production : MQTTS et reverse proxy HTTPS.
