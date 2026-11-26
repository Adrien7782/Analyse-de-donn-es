"""
Génère l'interface locale (interface.html) à partir de indicateurs.json.

Les données sont intégrées directement dans la page : elle s'ouvre par un
double-clic dans le navigateur, sans serveur ni connexion internet.

Usage : python generer_interface.py     (génère puis ouvre la page)
"""
import json
import webbrowser
from pathlib import Path

DOSSIER = Path(__file__).parent
FICHIER_DONNEES = DOSSIER / "indicateurs.json"
FICHIER_DATASET = DOSSIER / "dataset_hebdomadaire.json"
FICHIER_GABARIT =DOSSIER / "interface_template.html"
FICHIER_SORTIE = DOSSIER / "interface.html"
MARQUEUR = "/*__DONNEES__*/null"


def generer(entree: Path = FICHIER_DONNEES, gabarit: Path = FICHIER_GABARIT,
            sortie: Path = FICHIER_SORTIE) -> Path:
    donnees = json.loads(entree.read_text(encoding="utf-8"))
    # Dataset hebdomadaire (page « Jeux de données »), produit par moteur.py
    if FICHIER_DATASET.exists():
        donnees["dataset"] = json.loads(FICHIER_DATASET.read_text(encoding="utf-8"))
    # "</" échappé pour qu'un texte ne puisse pas fermer la balise <script>
    js = json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")
    html = gabarit.read_text(encoding="utf-8")
    if MARQUEUR not in html:
        raise ValueError(f"Marqueur {MARQUEUR} introuvable dans {gabarit.name}")
    sortie.write_text(html.replace(MARQUEUR, js), encoding="utf-8")
    return sortie


if __name__ == "__main__":
    page = generer()
    print(f"Interface générée : {page}")
    webbrowser.open(page.resolve().as_uri())
