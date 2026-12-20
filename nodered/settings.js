// Configuration Node-RED (copiée dans /data/settings.js au démarrage par start.sh).
const path = require("path");

// bcryptjs est installé avec Node-RED : on le résout depuis le dossier de l'application.
const bcrypt = require(require.resolve("bcryptjs", { paths: ["/usr/src/node-red"] }));

const user = process.env.NODERED_ADMIN_USER || "admin";
const pass = process.env.NODERED_ADMIN_PASSWORD;
if (!pass) {
  throw new Error("NODERED_ADMIN_PASSWORD est absent du fichier .env : démarrage refusé (aucun accès anonyme).");
}
const hash = bcrypt.hashSync(pass, 8);

module.exports = {
  flowFile: "flows.json",
  uiPort: process.env.PORT || 1880,

  // Les identifiants sont fournis par flows_cred.json (généré depuis .env au démarrage).
  credentialSecret: false,

  // Éditeur et API d'administration : identifiant + mot de passe
  adminAuth: {
    type: "credentials",
    users: [{ username: user, password: hash, permissions: "*" }],
  },
  // Dashboard (routes HTTP des nœuds) : même compte, en authentification basique
  httpNodeAuth: { user: user, pass: hash },

  // Contexte global conservé sur disque : mode PRESENCE/ABSENCE, états "device shadow"...
  // Le store "memory" sert aux objets non sérialisables (minuteries).
  contextStorage: {
    default: { module: "localfilesystem" },
    memory: { module: "memory" },
  },

  logging: { console: { level: "info", metrics: false, audit: false } },
  editorTheme: { projects: { enabled: false } },
};
