"""Simulateur Smart Home : objets (capteurs, actionneurs) + passerelle edge.

- Objets : température, luminosité, mouvement (PIR), porte ; lampe, chauffage, alarme.
- Passerelle (edge) : lissage et filtrage local des mesures avant publication
  (moyenne glissante + publication sur variation ou à intervalle maximal).
- Les actionneurs exécutent les commandes reçues puis publient leur état réel (retenu).
- Testament MQTT : le broker publie OFFLINE si la passerelle disparaît brutalement.
"""
import json
import os
import random
import signal
import sys
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


def env_requis(nom):
    valeur = os.getenv(nom)
    if not valeur:
        print(f"[ERREUR] Variable d'environnement {nom} absente (voir .env)", flush=True)
        sys.exit(1)
    return valeur


BROKER_HOST = os.getenv("MQTT_HOST", "broker")
BROKER_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = env_requis("MQTT_USER_SIMULATOR")
MQTT_PASS = env_requis("MQTT_PASS_SIMULATOR")

PERIODE = float(os.getenv("SIM_PERIODE", "5"))              # secondes entre deux mesures
DELAI_ACTIONNEUR = float(os.getenv("SIM_DELAI_ACTIONNEUR", "1.0"))  # temps d'exécution simulé
PROBA_PIR = float(os.getenv("SIM_PIR_PROB", "0.20"))
PROBA_PORTE = float(os.getenv("SIM_DOOR_PROB", "0.10"))
DEMO_MODE = os.getenv("SIM_DEMO_MODE", "0").strip().lower() in {"1", "true", "yes", "on"}
DUREE_PORTE_OUVERTE = 2.0
HEARTBEAT = float(os.getenv("SIM_HEARTBEAT", "30"))         # publication forcée au plus tard toutes les N s
SIM_STATE_PATH = os.getenv("SIM_STATE_PATH", "/data/occupation.json")

TOPIC_STATUS = "maison/systeme/passerelle/statut"
TOPIC_TEMP = "maison/salon/capteur/temp_01"
TOPIC_LUX = "maison/salon/capteur/lux_01"
TOPIC_PIR = "maison/entree/capteur/pir_01"
TOPIC_DOOR = "maison/entree/capteur/door_01"
TOPIC_OCCUPATION = "maison/systeme/occupation"

# actionneur -> (pièce, états autorisés, état initial)
ACTIONNEURS = {
    "lampe_salon": ("salon", {"ON", "OFF"}, "OFF"),
    "chauffage_salon": ("salon", {"ON", "OFF"}, "OFF"),
    "alarme_maison": ("entree", {"ACTIVEE", "DESACTIVEE"}, "DESACTIVEE"),
}
etat_actionneurs = {nom: defaut for nom, (_, _, defaut) in ACTIONNEURS.items()}
etats_connus = set()          # états retenus relus au démarrage (reprise après redémarrage)
connecte = threading.Event()


def charger_occupation():
    try:
        with open(SIM_STATE_PATH, encoding="utf-8") as fichier:
            valeur = json.load(fichier)["occupants"]
    except FileNotFoundError:
        return 0
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        raise RuntimeError(f"Impossible de lire l'état d'occupation {SIM_STATE_PATH}: {erreur}") from erreur

    if not isinstance(valeur, int) or valeur < 0:
        raise RuntimeError(f"Nombre d'occupants invalide dans {SIM_STATE_PATH}: {valeur!r}")
    return valeur


def enregistrer_occupation(valeur):
    dossier = os.path.dirname(SIM_STATE_PATH)
    if dossier:
        os.makedirs(dossier, exist_ok=True)
    temporaire = SIM_STATE_PATH + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as fichier:
        json.dump({"occupants": valeur}, fichier)
    os.replace(temporaire, SIM_STATE_PATH)


occupants_simules = charger_occupation()


def iso_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def statut_payload(statut):
    return json.dumps({"passerelle_id": "passerelle_edge_01", "statut": statut, "ts": iso_now()})


# ---------------------------------------------------------------- traitement edge
class FiltreEdge:
    """Moyenne glissante + publication sur variation ou à l'échéance du heartbeat."""

    def __init__(self, fenetre, seuil):
        self.valeurs = deque(maxlen=fenetre)
        self.seuil = seuil
        self.derniere = None
        self.dernier_envoi = 0.0

    def traiter(self, brute):
        self.valeurs.append(brute)
        moyenne = sum(self.valeurs) / len(self.valeurs)
        maintenant = time.monotonic()
        if (self.derniere is None or abs(moyenne - self.derniere) >= self.seuil
                or maintenant - self.dernier_envoi >= HEARTBEAT):
            self.derniere = moyenne
            self.dernier_envoi = maintenant
            return moyenne
        return None


# ---------------------------------------------------------------- MQTT
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="passerelle_edge_01")
client.username_pw_set(MQTT_USER, MQTT_PASS)
client.will_set(TOPIC_STATUS, statut_payload("OFFLINE"), qos=1, retain=True)
client.reconnect_delay_set(min_delay=1, max_delay=30)


def publier_etat(actionneur, source):
    piece = ACTIONNEURS[actionneur][0]
    client.publish(
        f"maison/{piece}/actionneur/{actionneur}/etat",
        json.dumps({
            "actionneur_id": actionneur,
            "piece": piece,
            "etat": etat_actionneurs[actionneur],
            "source": source,
            "ts": iso_now(),
        }),
        qos=1, retain=True,
    )


def appliquer(actionneur, nouvel_etat, source):
    etat_actionneurs[actionneur] = nouvel_etat
    print(f"[ETAT] {actionneur} -> {nouvel_etat} (source : {source})", flush=True)
    publier_etat(actionneur, source)


def on_connect(cl, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print(f"[OK] Connecté au broker MQTT ({BROKER_HOST}:{BROKER_PORT})", flush=True)
        cl.publish(TOPIC_STATUS, statut_payload("ONLINE"), qos=1, retain=True)
        cl.subscribe("maison/+/actionneur/+/commande", qos=1)
        cl.subscribe("maison/+/actionneur/+/etat", qos=1)   # relecture des états retenus
        connecte.set()
    else:
        print(f"[ERREUR] Échec de connexion MQTT : {reason_code}", flush=True)


def on_disconnect(cl, userdata, flags, reason_code, properties=None):
    connecte.clear()
    print(f"[WARN] Déconnecté du broker ({reason_code}), reconnexion automatique...", flush=True)


def on_message(cl, userdata, msg):
    try:
        parts = msg.topic.split("/")
        if len(parts) != 5 or parts[2] != "actionneur":
            return
        actionneur, type_msg = parts[3], parts[4]
        if actionneur not in ACTIONNEURS:
            print(f"[WARN] Actionneur inconnu ignoré : {actionneur}", flush=True)
            return
        payload = json.loads(msg.payload.decode("utf-8"))
        etat = payload.get("etat")
        if etat not in ACTIONNEURS[actionneur][1]:
            print(f"[WARN] État invalide ignoré pour {actionneur} : {etat!r}", flush=True)
            return

        if type_msg == "etat":
            # Seuls les messages retenus relus au démarrage nous intéressent :
            # nos propres publications reviennent avec retain=False.
            if msg.retain and actionneur not in etats_connus:
                etat_actionneurs[actionneur] = etat
                etats_connus.add(actionneur)
                print(f"[REPRISE] {actionneur} = {etat}", flush=True)
            return

        source = payload.get("source", "NODE_RED")
        print(f"[CMD] {actionneur} <- {etat} (source : {source})", flush=True)
        # Exécution simulée avec un petit délai : l'état rapporté suit la commande
        threading.Timer(DELAI_ACTIONNEUR, appliquer, args=(actionneur, etat, source)).start()
    except (ValueError, AttributeError, UnicodeDecodeError) as e:
        print(f"[ERREUR] Message ignoré sur {msg.topic} : {e}", flush=True)


client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_message = on_message


def arret(signum, frame):
    print("[INFO] Arrêt demandé : publication OFFLINE puis déconnexion", flush=True)
    try:
        client.publish(TOPIC_STATUS, statut_payload("OFFLINE"), qos=1, retain=True).wait_for_publish(2)
    except Exception:
        pass
    client.loop_stop()
    client.disconnect()
    sys.exit(0)


signal.signal(signal.SIGTERM, arret)
signal.signal(signal.SIGINT, arret)


def mesure(topic, capteur_id, piece, type_, valeur, unite=None, etat=None, retain=False,
           direction=None, passage_id=None):
    corps = {"capteur_id": capteur_id, "piece": piece, "type": type_, "valeur": valeur, "ts": iso_now()}
    if unite:
        corps["unite"] = unite
    if etat:
        corps["etat"] = etat
    if direction:
        corps["direction"] = direction
    if passage_id:
        corps["passage_id"] = passage_id
    client.publish(topic, json.dumps(corps), qos=1, retain=retain)


def simuler_passage(direction=None):
    global occupants_simules

    if direction is None:
        direction = "ENTREE" if occupants_simules == 0 or random.random() < 0.5 else "SORTIE"
    if direction == "ENTREE":
        occupants_simules += 1
    elif direction == "SORTIE" and occupants_simules > 0:
        occupants_simules -= 1
    else:
        raise ValueError(f"Passage invalide pour {occupants_simules} occupant(s) : {direction!r}")

    enregistrer_occupation(occupants_simules)
    passage_id = uuid.uuid4().hex
    print(f"[PASSAGE] {direction} (occupants simulés : {occupants_simules})", flush=True)
    mesure(TOPIC_DOOR, "door_01", "entree", "porte", 1, etat="OUVERTE",
           direction=direction, passage_id=passage_id)
    time.sleep(DUREE_PORTE_OUVERTE)
    mesure(TOPIC_PIR, "pir_01", "entree", "mouvement", 1, etat="DETECTE",
           direction=direction, passage_id=passage_id)
    mesure(TOPIC_DOOR, "door_01", "entree", "porte", 0, etat="FERMEE",
           retain=True, direction=direction, passage_id=passage_id)
    client.publish(
        TOPIC_OCCUPATION,
        json.dumps({"type": "occupation", "occupants": occupants_simules}),
        qos=1,
        retain=True,
    )


def scenario_demo():
    while True:
        while occupants_simules > 0:
            simuler_passage("SORTIE")
            yield PERIODE

        print("[DEMO] Mode ABSENCE : maison vide pendant 35 secondes.", flush=True)
        yield 35
        print("[DEMO] Intrusion simulée : mouvement PIR sans passage confirmé.", flush=True)
        mesure(TOPIC_PIR, "pir_01", "entree", "mouvement", 1, etat="DETECTE")
        yield 35

        for _ in range(2):
            simuler_passage("ENTREE")
            yield PERIODE
        print("[DEMO] Mode PRESENCE : 2 occupants pendant 30 secondes.", flush=True)
        yield 30

        for _ in range(2):
            simuler_passage("SORTIE")
            yield PERIODE


def main():
    print("[INFO] Démarrage de la passerelle IoT...", flush=True)
    client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=30)
    client.loop_start()

    connecte.wait()
    time.sleep(2)  # laisse arriver les états retenus (reprise après redémarrage)
    for nom in ACTIONNEURS:
        publier_etat(nom, "INITIAL")  # état courant (relu ou par défaut), retenu pour les nouveaux abonnés

    temperature, filtre_t = 20.5, FiltreEdge(fenetre=3, seuil=0.1)
    filtre_l = FiltreEdge(fenetre=3, seuil=10)
    mesure(TOPIC_DOOR, "door_01", "entree", "porte", 0, etat="FERMEE", retain=True)
    client.publish(
        TOPIC_OCCUPATION,
        json.dumps({"type": "occupation", "occupants": occupants_simules}),
        qos=1,
        retain=True,
    )
    demo = scenario_demo() if DEMO_MODE else None
    prochaine_action_demo = time.monotonic() + 2
    if DEMO_MODE:
        print("[DEMO] Scénario déterministe activé.", flush=True)

    while True:
        if connecte.is_set():
            chauffe = etat_actionneurs["chauffage_salon"] == "ON"
            temperature = max(14.0, min(28.0, temperature + (0.25 if chauffe else -0.10) + random.uniform(-0.15, 0.15)))
            val_t = filtre_t.traiter(temperature)
            if val_t is not None:
                mesure(TOPIC_TEMP, "temp_01", "salon", "temperature", round(val_t, 2), unite="°C")

            base_lux = 450 if etat_actionneurs["lampe_salon"] == "ON" else 180
            lux = int(max(0, min(1000, base_lux + random.randint(-40, 40))))
            val_l = filtre_l.traiter(lux)
            if val_l is not None:
                mesure(TOPIC_LUX, "lux_01", "salon", "luminosite", int(val_l), unite="lux")

            if not DEMO_MODE and random.random() < PROBA_PIR:
                mesure(TOPIC_PIR, "pir_01", "entree", "mouvement", 1, etat="DETECTE")

            if not DEMO_MODE and random.random() < PROBA_PORTE:
                simuler_passage()
            if demo and time.monotonic() >= prochaine_action_demo:
                prochaine_action_demo = time.monotonic() + next(demo)
        time.sleep(PERIODE)


if __name__ == "__main__":
    main()
