"""
Moteur de calcul de l'indicateur de décrochage scolaire.

Entrée  : modele_donnees_moteur.json  (modèle de données commun)
Sortie  : indicateurs.json             (indices F, R, D et indicateur par étudiant)

Convention :
- les indices F, R et D sont des scores d'ASSIDUITÉ
  (0 % = aucune assiduité, 100 % = objectif pleinement atteint) ;
- l'indicateur final est un pourcentage de DÉCROCHAGE
  (0 % = étudiant assidu, 100 % = décrochage total), d'où l'inversion :

    Indicateur = (a*(100-F) + b*(100-R) + c*(100-D)) / (a + b + c)
"""
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

# ==============================================================================
# PARAMÈTRES (à ajuster)
# ==============================================================================
DOSSIER = Path(__file__).parent
FICHIER_ENTREE = DOSSIER / "modele_donnees_moteur.json"
FICHIER_SORTIE = DOSSIER / "indicateurs.json"

# Coefficients de la formule finale (normalisés : a+b+c n'a pas besoin de valoir 1)
COEF_A_F = 0.4  # F est l'indice le plus discriminant
COEF_B_R = 0.3
COEF_C_D = 0.3

# --- Indice F : fréquence et régularité de connexion ---
SESSIONS_PAR_SEMAINE = 3          # objectif hebdomadaire
DUREE_SESSION_CIBLE_SEC = 20 * 60  # une session "complète" dure au moins 20 min
# Une session plus courte compte au prorata (10 min = 0,5 session).

# --- Indice R : taux d'activité ---
DELAI_LECTURE_JOURS = 7            # un message "récent" doit être lu dans ce délai
QUESTIONS_PAR_SESSION = 1          # objectif : au moins 1 question par session
TYPES_QUESTION = {"poster_message"}                     # = ouvrir un nouveau sujet
TYPES_REPONSE = {"repondre_message", "citer_message"}   # = répondre / réagir
# Poids 0 = règle désactivée. La règle "1 question par session" est désactivée :
# trop exigeante (sessions courtes et nombreuses), le nombre de questions reste
# toutefois indiqué dans les détails de R.
POIDS_SOUS_INDICES_R = {"lecture": 1.0, "questions": 0.0, "reponses_sollicitations": 1.0}

# --- Indice D : pluralité des interlocuteurs ---
SEUIL_TAILLE_CLASSE = 20           # en dessous : petite classe
INTERLOCUTEURS_MIN_PETITE_CLASSE = 5
PART_INTERLOCUTEURS_GRANDE_CLASSE = 0.30
TYPES_INTERACTION = {"repondre_message", "citer_message"}  # l'étudiant "parle à" quelqu'un

# Niveaux de l'indicateur (borne haute exclue, sauf 100 %)
NIVEAUX = [
    (20, 1, "Pas de décrochage, élève sérieux"),
    (40, 2, "Perte d'assiduité"),
    (60, 3, "Décrochage menaçant"),
    (80, 4, "Décrochage imminent"),
    (100, 5, "Décrochage total"),
]


# ==============================================================================
# OUTILS
# ==============================================================================
def dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def lundi(d: datetime):
    """Date du lundi de la semaine contenant d."""
    return (d - timedelta(days=d.weekday())).date()


def moyenne_ponderee(valeurs: dict, poids: dict):
    """Moyenne pondérée des valeurs non None (un sous-indice sans objet est ignoré)."""
    dispo = {k: v for k, v in valeurs.items() if v is not None and poids.get(k, 0) > 0}
    if not dispo:
        return 1.0
    total_poids = sum(poids[k] for k in dispo)
    return sum(v * poids[k] for k, v in dispo.items()) / total_poids


def niveau(pourcentage: float) -> dict:
    for borne, num, libelle in NIVEAUX:
        if pourcentage < borne or borne == 100:
            return {"niveau": num, "libelle": libelle}


def assiduite_pct(assiduite: float) -> float:
    """Convertit un score d'assiduité (0..1) en pourcentage (100 % = assidu)."""
    return round(100 * assiduite, 1)


# ==============================================================================
# PRÉPARATION DES DONNÉES
# ==============================================================================
def preparer(modele: dict) -> dict:
    messages = {int(k): v for k, v in modele["messages"].items()}
    for m in messages.values():
        m["ts"] = dt(m["timestamp"])

    # Racine (premier message) de chaque fil de discussion
    def racine(id_msg):
        vus = set()
        while messages[id_msg]["id_parent"] in messages and id_msg not in vus:
            vus.add(id_msg)
            id_msg = messages[id_msg]["id_parent"]
        return id_msg

    fils = defaultdict(list)  # racine -> messages du fil
    for id_msg, m in messages.items():
        m["racine"] = racine(id_msg)
        fils[m["racine"]].append(m)

    traces = {}
    for u in modele["utilisateurs"]:
        lst = []
        for s in u["sessions"]:
            for t in s["traces"]:
                t["ts"] = dt(t["timestamp"])
                lst.append(t)
        traces[u["utilisateur"]] = lst

    debut = dt(modele["metadata"]["periode"]["debut"])
    fin = dt(modele["metadata"]["periode"]["fin"])
    semaines = []
    s = lundi(debut)
    while s <= lundi(fin):
        semaines.append(s)
        s += timedelta(days=7)

    return {"messages": messages, "fils": fils, "traces": traces, "semaines": semaines}


# ==============================================================================
# INDICE F : FRÉQUENCE ET RÉGULARITÉ DE CONNEXION
# ==============================================================================
def indice_F(sessions: list, semaines: list) -> dict:
    """
    Chaque semaine de la période, l'étudiant doit cumuler SESSIONS_PAR_SEMAINE
    sessions de DUREE_SESSION_CIBLE_SEC. Score hebdo = min(sessions équivalentes / 3, 1).
    Les semaines sans connexion valent 0 : la régularité est donc prise en compte.
    """
    credit = defaultdict(float)
    for s in sessions:
        credit[lundi(dt(s["debut"]))] += min(s["duree_sec"] / DUREE_SESSION_CIBLE_SEC, 1.0)

    scores = [min(credit.get(w, 0) / SESSIONS_PAR_SEMAINE, 1.0) for w in semaines]
    assiduite = sum(scores) / len(scores)

    debuts = sorted(dt(s["debut"]) for s in sessions)
    ecarts_j = [(b - a).total_seconds() / 86400 for a, b in zip(debuts, debuts[1:])]
    durees = [s["duree_sec"] for s in sessions]

    return {
        "valeur": assiduite_pct(assiduite),
        "details": {
            "nb_sessions": len(sessions),
            "nb_sessions_20min": sum(d >= DUREE_SESSION_CIBLE_SEC for d in durees),
            "duree_moyenne_session_min": round(sum(durees) / len(durees) / 60, 1) if durees else 0,
            "nb_semaines_periode": len(semaines),
            "nb_semaines_objectif_atteint": sum(sc >= 1 for sc in scores),
            "nb_semaines_sans_connexion": sum(credit.get(w, 0) == 0 for w in semaines),
            "ecart_moyen_entre_sessions_jours": round(sum(ecarts_j) / len(ecarts_j), 1) if ecarts_j else None,
            "ecart_max_entre_sessions_jours": round(max(ecarts_j), 1) if ecarts_j else None,
            "semaines": [
                {"debut": w.isoformat(), "sessions_equivalentes": round(credit.get(w, 0), 2),
                 "score": round(sc, 3)}
                for w, sc in zip(semaines, scores)
            ],
        },
    }


# ==============================================================================
# INDICE R : TAUX D'ACTIVITÉ
# ==============================================================================
def indice_R(etudiant: str, sessions: list, traces: list, data: dict) -> dict:
    messages, fils = data["messages"], data["fils"]
    delai = timedelta(days=DELAI_LECTURE_JOURS)

    # 1) Lecture des messages récents -----------------------------------------
    # Messages "à lire" : écrits par d'autres dans les forums que l'étudiant fréquente.
    forums = {t["cible"]["id_forum"] for t in traces if t["cible"]["id_forum"] is not None}
    a_lire = [m for m in messages.values() if m["id_forum"] in forums and m["auteur"] != etudiant]

    lectures = defaultdict(list)  # id_msg -> dates de lecture
    for t in traces:
        id_msg = t["cible"]["id_msg"]
        if id_msg not in messages:
            continue
        if t["type_action"] == "afficher_contenu_message":
            lectures[id_msg].append(t["ts"])
        elif t["type_action"] == "afficher_fil_discussion":
            # Afficher un fil = lire tous les messages du fil déjà publiés
            for m in fils[messages[id_msg]["racine"]]:
                if m["ts"] <= t["ts"]:
                    lectures[m["id_msg"]].append(t["ts"])

    lus = sum(
        any(m["ts"] <= d <= m["ts"] + delai for d in lectures.get(m["id_msg"], []))
        for m in a_lire
    )
    taux_lecture = lus / len(a_lire) if a_lire else None

    # 2) Questions posées par session -----------------------------------------
    nb_questions = sum(t["type_action"] in TYPES_QUESTION for t in traces)
    taux_questions = (
        min(nb_questions / (len(sessions) * QUESTIONS_PAR_SESSION), 1.0) if sessions else 0.0
    )

    # 3) Réponses aux sollicitations ("tags") ---------------------------------
    # Pas de tag dans les données : on considère qu'un étudiant est sollicité
    # quand quelqu'un répond directement à l'un de ses messages.
    sollicitations = [
        m for m in messages.values() if m["auteur_parent"] == etudiant and m["auteur"] != etudiant
    ]
    reponses = [t for t in traces if t["type_action"] in TYPES_REPONSE]
    repondues = sum(
        any(
            r["ts"] > m["ts"]
            and (r["cible"]["id_parent"] == m["id_msg"] or r["cible"]["id_msg"] == m["id_msg"])
            for r in reponses
        )
        for m in sollicitations
    )
    taux_reponses = repondues / len(sollicitations) if sollicitations else None

    sous = {
        "lecture": taux_lecture,
        "questions": taux_questions,
        "reponses_sollicitations": taux_reponses,
    }
    assiduite = moyenne_ponderee(sous, POIDS_SOUS_INDICES_R)

    return {
        "valeur": assiduite_pct(assiduite),
        "details": {
            "messages_recents_a_lire": len(a_lire),
            "messages_lus_dans_le_delai": lus,
            "pct_lecture": round(100 * taux_lecture, 1) if taux_lecture is not None else None,
            "nb_questions": nb_questions,
            "questions_par_session": round(nb_questions / len(sessions), 2) if sessions else 0,
            "nb_sollicitations": len(sollicitations),
            "nb_sollicitations_repondues": repondues,
            "pct_reponses_sollicitations": round(100 * taux_reponses, 1) if taux_reponses is not None else None,
            "nb_actions_hors_connexion": sum(t["categorie"] != "connexion" for t in traces),
        },
    }


# ==============================================================================
# INDICE D : PLURALITÉ DES INTERLOCUTEURS
# ==============================================================================
def seuil_interlocuteurs(taille_classe: int) -> int:
    camarades = taille_classe - 1
    if taille_classe < SEUIL_TAILLE_CLASSE:
        return max(1, min(INTERLOCUTEURS_MIN_PETITE_CLASSE, camarades))
    return max(1, math.ceil(PART_INTERLOCUTEURS_GRANDE_CLASSE * camarades))


def indice_D(traces: list, taille_classe: int) -> dict:
    interlocuteurs = defaultdict(int)
    for t in traces:
        if t["type_action"] in TYPES_INTERACTION and t["cible"]["interlocuteur"]:
            interlocuteurs[t["cible"]["interlocuteur"]] += 1

    seuil = seuil_interlocuteurs(taille_classe)
    assiduite = min(len(interlocuteurs) / seuil, 1.0)

    return {
        "valeur": assiduite_pct(assiduite),
        "details": {
            "nb_interlocuteurs": len(interlocuteurs),
            "seuil_attendu": seuil,
            "pct_classe_touchee": round(100 * len(interlocuteurs) / max(1, taille_classe - 1), 1),
            "interlocuteurs": dict(sorted(interlocuteurs.items(), key=lambda x: -x[1])),
        },
    }


# ==============================================================================
# CALCUL GLOBAL
# ==============================================================================
def calculer(modele: dict) -> dict:
    data = preparer(modele)
    taille_classe = len(modele["utilisateurs"])
    total_coef = COEF_A_F + COEF_B_R + COEF_C_D

    resultats = []
    for u in modele["utilisateurs"]:
        nom = u["utilisateur"]
        sessions, traces = u["sessions"], data["traces"][nom]

        F = indice_F(sessions, data["semaines"])
        R = indice_R(nom, sessions, traces, data)
        D = indice_D(traces, taille_classe)

        valeur = round(
            (COEF_A_F * (100 - F["valeur"]) + COEF_B_R * (100 - R["valeur"])
             + COEF_C_D * (100 - D["valeur"])) / total_coef, 1
        )
        resultats.append({
            "utilisateur": nom,
            "indicateur_decrochage": valeur,
            **niveau(valeur),
            "indices": {"F": F, "R": R, "D": D},
        })

    resultats.sort(key=lambda r: -r["indicateur_decrochage"])
    # Rang 1 = étudiant le plus assidu (indicateur le plus bas)
    for rang, r in enumerate(sorted(resultats, key=lambda r: r["indicateur_decrochage"]), start=1):
        r["rang"] = rang

    repartition = {libelle: 0 for _, _, libelle in NIVEAUX}
    for r in resultats:
        repartition[r["libelle"]] += 1

    return {
        "metadata": {
            "genere_le": datetime.now().isoformat(timespec="seconds"),
            "source": FICHIER_ENTREE.name,
            "periode": modele["metadata"]["periode"],
            "nb_semaines": len(data["semaines"]),
            "taille_classe": taille_classe,
            "formule": "(a*(100-F) + b*(100-R) + c*(100-D)) / (a+b+c)",
            "sens_indices": "assiduité : 100 % = objectif atteint, 0 % = aucune assiduité",
            "parametres": {
                "coefficients": {"a_F": COEF_A_F, "b_R": COEF_B_R, "c_D": COEF_C_D},
                "F": {"sessions_par_semaine": SESSIONS_PAR_SEMAINE,
                      "duree_session_cible_min": DUREE_SESSION_CIBLE_SEC // 60},
                "R": {"delai_lecture_jours": DELAI_LECTURE_JOURS,
                      "questions_par_session": QUESTIONS_PAR_SESSION,
                      "types_question": sorted(TYPES_QUESTION),
                      "types_reponse": sorted(TYPES_REPONSE),
                      "poids_sous_indices": POIDS_SOUS_INDICES_R},
                "D": {"seuil_interlocuteurs": seuil_interlocuteurs(taille_classe),
                      "types_interaction": sorted(TYPES_INTERACTION)},
            },
            "niveaux": [{"niveau": n, "jusqu_a": b, "libelle": l} for b, n, l in NIVEAUX],
        },
        "synthese": {
            "indicateur_moyen": round(sum(r["indicateur_decrochage"] for r in resultats) / len(resultats), 1),
            "moyennes_indices": {
                k: round(sum(r["indices"][k]["valeur"] for r in resultats) / len(resultats), 1)
                for k in ("F", "R", "D")
            },
            "repartition_par_niveau": repartition,
        },
        "etudiants": resultats,
    }


if __name__ == "__main__":
    with open(FICHIER_ENTREE, encoding="utf-8") as f:
        modele = json.load(f)

    sortie = calculer(modele)

    with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=2)

    print(f"{'Étudiant':<16}{'F':>7}{'R':>7}{'D':>7}{'Indic.':>8}  Niveau")
    print("-" * 70)
    for r in sortie["etudiants"]:
        i = r["indices"]
        print(f"{r['utilisateur']:<16}{i['F']['valeur']:>7}{i['R']['valeur']:>7}{i['D']['valeur']:>7}"
              f"{r['indicateur_decrochage']:>8}  {r['libelle']}")
    print("-" * 70)
    print(f"Résultats écrits dans {FICHIER_SORTIE.name}")

    # Régénère l'interface locale avec les nouveaux résultats
    from generer_interface import generer
    print(f"Interface mise à jour : {generer().name}")
