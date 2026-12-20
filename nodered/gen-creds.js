// Génère /data/flows_cred.json à partir des variables d'environnement (.env).
// Les identifiants ne sont donc ni dans le code, ni dans flows.json, ni dans l'image.
// Le chiffrement du fichier est désactivé (credentialSecret: false dans settings.js) :
// le fichier reste dans le volume du conteneur, droits 600.
const fs = require("fs");

const requis = ["MQTT_USER_NODERED", "MQTT_PASS_NODERED", "MYSQL_USER", "MYSQL_PASSWORD"];
const manquants = requis.filter((k) => !process.env[k]);
if (manquants.length) {
  console.error("[gen-creds] Variables manquantes dans .env : " + manquants.join(", "));
  process.exit(1);
}

const credentials = {
  // identifiants des nœuds de configuration de flows.json
  cfg_mqtt_broker: { user: process.env.MQTT_USER_NODERED, password: process.env.MQTT_PASS_NODERED },
  cfg_mariadb: { user: process.env.MYSQL_USER, password: process.env.MYSQL_PASSWORD },
};

fs.writeFileSync("/data/flows_cred.json", JSON.stringify(credentials, null, 2), { mode: 0o600 });
console.log("[gen-creds] flows_cred.json généré (MQTT + MariaDB)");
