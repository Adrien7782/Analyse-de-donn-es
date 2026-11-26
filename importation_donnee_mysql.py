import csv
import json
import re
from collections import defaultdict
from datetime import datetime, time, timedelta
from pathlib import Path

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Source des données : "csv" (export phpMyAdmin de la table transition)
# ou "mysql" (connexion directe, nécessite le réseau de l'université / VPN).
SOURCE = "csv"
CSV_PATH = Path(__file__).with_name("transition.csv")

DB_CONFIG = {
    "host": "ensim-lamp.univ-lemans.fr",
    "user": "e2202507",
    "database": "e2202507",
}

SESSION_TIMEOUT_SEC = 1800  # Nouvelle session après 30 min d'inactivité

# Comptes mis de côté : leurs traces et sessions ne figurent pas dans le modèle,
# et ils ne sont jamais retenus comme interlocuteurs. Leurs messages restent dans
# le référentiel "messages" (pour garder la structure des fils de discussion).
# guest, insauser1 : comptes de test ; madeth, ntricoit, sebastien : quasi aucune
# trace (2 à 31), probablement pas des étudiants de la promotion.
COMPTES_EXCLUS = {"admin", "guest", "insauser1", "madeth", "ntricoit", "sebastien"}
OUTPUT_JSON_PATH = Path(__file__).with_name("modele_donnees_moteur.json")


# ==============================================================================
# FONCTIONS DE NORMALISATION ET PARSING
# ==============================================================================
def normaliser_action(titre_brut: str) -> tuple[str, str]:
    """
    Transforme le libellé SQL 'Titre' en un couple (type_action, categorie).
    Catégories possibles : 'connexion', 'active', 'passive'.
    """
    t = (titre_brut or "").strip().lower()

    if t == "connexion":
        return "connexion", "connexion"
    if "poster un nouveau message" in t:
        return "poster_message", "active"
    if "répondre à un message" in t or "repondre a un message" in t:
        return "repondre_message", "active"
    if "citer un message" in t:
        return "citer_message", "active"
    if "afficher une structure" in t:
        return "afficher_structure", "passive"
    if "visiter un lien" in t:
        return "visiter_lien_hypertexte", "passive"
    if "afficher les titres" in t:
        return "afficher_titres_forum", "passive"
    if "afficher le contenu" in t:
        return "afficher_contenu_message", "passive"
    if "afficher le fil de discussion" in t:
        return "afficher_fil_discussion", "passive"
    if t.startswith("download"):
        return "telecharger_fichier", "passive"
    if t.startswith("upload"):
        return "deposer_fichier", "active"
    if "scrollbar" in t:
        return "bouger_scrollbar", "passive"
    if "plier" in t or "déplier" in t or "deplier" in t:
        return "plier_deplier_element", "passive"

    # Fallback générique si un nouveau libellé apparaît en base
    slug = re.sub(r"[^a-z0-9]+", "_", t).strip("_") or "action_inconnue"
    return slug, "passive"


def parse_attributs(attr_brut: str) -> dict:
    """
    Nettoie et parse la colonne Attribut (ex: '$IDForum=7,IDMsg=1163$' ou
    'IDForum=7,IDMsg=1164, IDParent=1163') en dictionnaire typé.
    """
    if not attr_brut:
        return {}

    cleaned = attr_brut.replace("$", "").strip()
    pairs = re.findall(r"([A-Za-z0-9_]+)\s*=\s*([^,]+)", cleaned)

    resultat = {}
    for cle, val in pairs:
        cle = cle.strip()
        val = val.strip()
        resultat[cle] = int(val) if val.isdigit() else val
    return resultat


def combine_datetime(d_val, t_val) -> datetime:
    """Fusionne les colonnes SQL Date et Heure en objet datetime."""
    if isinstance(d_val, str):
        d_val = datetime.strptime(d_val, "%Y-%m-%d").date()

    if isinstance(t_val, timedelta):
        total_sec = int(t_val.total_seconds())
        t_val = time(total_sec // 3600, (total_sec % 3600) // 60, total_sec % 60)
    elif isinstance(t_val, str):
        t_val = datetime.strptime(t_val, "%H:%M:%S").time()

    return datetime.combine(d_val, t_val)


def delai_to_seconds(delai_val) -> int:
    """Convertit la colonne Delai (TIME, timedelta ou NULL) en entier (secondes)."""
    if delai_val is None:
        return 0
    if isinstance(delai_val, timedelta):
        return int(delai_val.total_seconds())
    if isinstance(delai_val, time):
        return delai_val.hour * 3600 + delai_val.minute * 60 + delai_val.second
    if isinstance(delai_val, str):
        parts = [int(p) for p in delai_val.split(":")]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return 0


# ==============================================================================
# EXTRACTION ET TRANSFORMATION EN MODÈLE DE DONNÉES
# ==============================================================================
def extraire_traces_csv(chemin: Path) -> list[dict]:
    """
    Lit l'export CSV phpMyAdmin de la table transition et renvoie les lignes
    dans le même format que extraire_traces_sql (valeurs NULL -> None, même tri).
    """
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        rows = [
            {k: (None if v == "NULL" else v) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]

    rows = [r for r in rows if r["Utilisateur"] and r["Utilisateur"].strip()]
    rows.sort(key=lambda r: (r["Date"], r["Heure"], int(r["IDTran"])))
    return rows


def extraire_traces_sql(config: dict) -> list[dict]:
    """Lit les enregistrements bruts de la table transition."""
    import mysql.connector  # importé ici : inutile en mode CSV

    conn = mysql.connector.connect(**config)
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT IDTran, Utilisateur, Titre, Attribut, Date, Heure, Delai, RefTran, Commentaire
        FROM transition
        WHERE Utilisateur IS NOT NULL AND Utilisateur != ''
        ORDER BY Date ASC, Heure ASC, IDTran ASC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def construire_modele_donnees(rows: list[dict]) -> dict:
    if not rows:
        raise ValueError("Aucune donnée extraite depuis la table transition.")

    # Passe 1 : Normalisation unitaire des lignes et construction de l'index des messages
    traces_normalisees = []
    messages_index = {}  # id_msg (int) -> métadonnées du message

    for row in rows:
        ts = combine_datetime(row["Date"], row["Heure"])
        type_action, categorie = normaliser_action(row["Titre"])
        attrs = parse_attributs(row["Attribut"])
        delai_sec = delai_to_seconds(row["Delai"])
        commentaire = row["Commentaire"].strip() if row["Commentaire"] else None

        id_forum = attrs.get("IDForum") if isinstance(attrs.get("IDForum"), int) else None
        id_msg = attrs.get("IDMsg") if isinstance(attrs.get("IDMsg"), int) else None
        id_parent = attrs.get("IDParent") if isinstance(attrs.get("IDParent"), int) else None

        utilisateur = row["Utilisateur"].strip()

        # Enregistrement dans le référentiel des messages si création/réponse.
        # "Citer un message" est exclu : son IDMsg désigne le message CITÉ (pas de
        # IDParent dans les traces), l'inclure écraserait l'auteur réel du message.
        if type_action in {"poster_message", "repondre_message"} and id_msg is not None:
            messages_index[id_msg] = {
                "id_msg": id_msg,
                "id_forum": id_forum,
                "id_parent": id_parent,
                "auteur": utilisateur,
                "auteur_parent": None,  # Résolu juste après la passe 1
                "type_creation": type_action,
                "timestamp": ts.isoformat(timespec="seconds"),
            }

        if utilisateur in COMPTES_EXCLUS:
            continue

        traces_normalisees.append({
            "id_tran": int(row["IDTran"]),
            "utilisateur": utilisateur,
            "ts_obj": ts,
            "timestamp": ts.isoformat(timespec="seconds"),
            "type_action": type_action,
            "categorie": categorie,
            "titre_brut": (row["Titre"] or "").strip(),
            "delai_sec": delai_sec,
            "ref_tran": int(row["RefTran"]) if row["RefTran"] is not None else 0,
            "qualite": {
                "scrollbar_inactive": (commentaire or "").lower() == "scrollbar inactive",
                "commentaire_brut": commentaire,
            },
            "cible": {
                "id_forum": id_forum,
                "id_msg": id_msg,
                "id_parent": id_parent,
                "interlocuteur": None,  # Résolu en passe 2
                "attributs": attrs,
            },
        })

    # Complétion de auteur_parent dans l'index des messages
    for msg in messages_index.values():
        parent_id = msg["id_parent"]
        if parent_id and parent_id in messages_index:
            msg["auteur_parent"] = messages_index[parent_id]["auteur"]

    # Passe 2 : Résolution des interlocuteurs et regroupement par utilisateur
    traces_par_utilisateur = defaultdict(list)

    for tr in traces_normalisees:
        cible = tr["cible"]
        type_act = tr["type_action"]
        auteur_cible = None

        if type_act in {"repondre_message", "citer_message"}:
            ref_id = cible["id_parent"] or cible["id_msg"]
            if ref_id in messages_index:
                auteur_cible = messages_index[ref_id]["auteur"]
        elif type_act in {"afficher_contenu_message", "afficher_fil_discussion"}:
            ref_id = cible["id_msg"]
            if ref_id in messages_index:
                auteur_cible = messages_index[ref_id]["auteur"]

        # On renseigne l'interlocuteur s'il s'agit d'un autre participant
        if auteur_cible and auteur_cible != tr["utilisateur"] and auteur_cible not in COMPTES_EXCLUS:
            cible["interlocuteur"] = auteur_cible

        traces_par_utilisateur[tr["utilisateur"]].append(tr)

    # Passe 3 : Reconstruction des sessions par utilisateur
    utilisateurs_formates = []
    total_sessions = 0

    for utilisateur in sorted(traces_par_utilisateur.keys()):
        user_traces = sorted(traces_par_utilisateur[utilisateur], key=lambda x: (x["ts_obj"], x["id_tran"]))
        sessions = []
        session_traces = []
        debut_session = None
        dernier_ts = None

        def cloturer_session(num: int, debut: datetime, fin: datetime, liste_tr: list) -> dict:
            # Nettoyage de la clé temporaire ts_obj avant sérialisation
            traces_propres = [{k: v for k, v in t.items() if k not in {"ts_obj", "utilisateur"}} for t in liste_tr]
            return {
                "id_session": f"{utilisateur}_S{num}",
                "debut": debut.isoformat(timespec="seconds"),
                "fin": fin.isoformat(timespec="seconds"),
                "duree_sec": int((fin - debut).total_seconds()),
                "traces": traces_propres,
            }

        for tr in user_traces:
            ts = tr["ts_obj"]
            nouvelle_session = (
                debut_session is None
                or tr["type_action"] == "connexion"
                or (ts - dernier_ts).total_seconds() > SESSION_TIMEOUT_SEC
            )

            if nouvelle_session and session_traces:
                sessions.append(cloturer_session(len(sessions) + 1, debut_session, dernier_ts, session_traces))
                session_traces = []
                debut_session = None

            if debut_session is None:
                debut_session = ts

            session_traces.append(tr)
            dernier_ts = ts

        if session_traces:
            sessions.append(cloturer_session(len(sessions) + 1, debut_session, dernier_ts, session_traces))

        total_sessions += len(sessions)
        utilisateurs_formates.append({
            "utilisateur": utilisateur,
            "sessions": sessions,
        })

    # Assemblage final du modèle de données
    timestamps_globaux = [t["ts_obj"] for t in traces_normalisees]
    messages_ordonnes = {str(k): messages_index[k] for k in sorted(messages_index.keys())}

    return {
        "metadata": {
            "modele": "traces_cmc_normalisees",
            "version": "1.0",
            "source_bdd": f"{DB_CONFIG['database']}.transition",
            "source_import": CSV_PATH.name if SOURCE == "csv" else "mysql",
            "regles_transformation": {
                "timeout_session_sec": SESSION_TIMEOUT_SEC,
                "comptes_exclus": sorted(COMPTES_EXCLUS),
            },
            "periode": {
                "debut": min(timestamps_globaux).isoformat(timespec="seconds"),
                "fin": max(timestamps_globaux).isoformat(timespec="seconds"),
            },
            "volumetrie": {
                "nb_utilisateurs": len(utilisateurs_formates),
                "nb_sessions": total_sessions,
                "nb_traces": len(traces_normalisees),
                "nb_messages": len(messages_ordonnes),
            },
        },
        "messages": messages_ordonnes,
        "utilisateurs": utilisateurs_formates,
    }


if __name__ == "__main__":
    if SOURCE == "csv":
        lignes_sql = extraire_traces_csv(CSV_PATH)
    else:
        lignes_sql = extraire_traces_sql(DB_CONFIG)
    modele_json = construire_modele_donnees(lignes_sql)

    with open(OUTPUT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(modele_json, f, ensure_ascii=False, indent=2)

    vol = modele_json["metadata"]["volumetrie"]
    print(
        f"Modèle généré ({OUTPUT_JSON_PATH.name}) : "
        f"{vol['nb_utilisateurs']} utilisateurs, {vol['nb_sessions']} sessions, "
        f"{vol['nb_traces']} traces, {vol['nb_messages']} messages."
    )