#!/bin/sh
# Prépare /data puis lance Node-RED (commande reçue en arguments).
set -e
cd /usr/src/node-red

# Configuration (authentification, stockage du contexte) : toujours réappliquée
cp settings.default.js /data/settings.js

# Identifiants MQTT / MariaDB lus dans l'environnement (.env) -> /data/flows_cred.json
node gen-creds.js

# Flows : copiés au premier démarrage seulement, pour ne pas écraser les modifications
# faites dans l'éditeur. FORCE_FLOWS=1 (ou docker compose down -v) réimporte la version du dépôt.
if [ "${FORCE_FLOWS:-0}" = "1" ] || [ ! -f /data/flows.json ]; then
  cp flows.default.json /data/flows.json
  echo "[start] flows.json importé depuis l'image"
fi

if [ -x ./entrypoint.sh ]; then
  exec ./entrypoint.sh "$@"
fi
exec "$@"
