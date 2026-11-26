# Choix du format du modèle de données : JSON plutôt que XML

## 1. Contexte

Notre chaîne de traitement se déroule en cinq étapes : corpus → modèle de données → moteur → indicateurs → visualisation.

L'étape 2 convertit la table `transition` de la base `e2202507` (26 246 traces d'activité sur un forum) dans un **modèle commun**. Ce modèle est la seule entrée du moteur de calcul. Il est indépendant de la source : si l'on ajoute une autre source de données, seule la conversion vers le modèle change, pas le moteur.

Pour ce modèle commun, deux formats étaient possibles : **JSON** ou **XML**. Nous avons choisi JSON.

Le fichier produit, `modele_donnees_moteur.json`, suit cette hiérarchie :

```
metadata      → source, règles de transformation, période, volumétrie
messages      → référentiel des messages (auteur, forum, message parent)
utilisateurs  → sessions → traces (action, catégorie, horodatage, cible, interlocuteur)
```

## 2. Avantages du JSON pour notre projet

### 2.1 Lecture directe par le moteur Python

Le moteur est écrit en Python. Une seule instruction, `json.load()`, transforme le fichier en dictionnaires et en listes Python, utilisables tout de suite :

```python
modele = json.load(open("modele_donnees_moteur.json", encoding="utf-8"))
for utilisateur in modele["utilisateurs"]:
    nb_sessions = len(utilisateur["sessions"])
```

En XML, il faudrait d'abord parcourir l'arbre (`ElementTree`, `lxml`), puis rechercher les balises une par une et reconvertir chaque valeur.

### 2.2 Types de données natifs

JSON distingue les nombres, les booléens, les chaînes, `null`, les listes et les objets. Les valeurs du modèle sont donc directement utilisables dans les calculs :

```json
"delai_sec": 251,
"scrollbar_inactive": true,
"interlocuteur": null
```

En XML, tout est du texte (`<delai_sec>251</delai_sec>`). Le moteur devrait reconvertir chaque nombre et chaque booléen, ce qui multiplie les risques d'erreur (champ vide, `"true"` ou `"1"`, etc.).

### 2.3 Fichier plus léger et lecture plus rapide

Pour comparer, nous avons converti automatiquement notre modèle en un XML de structure identique, avec la même indentation, puis lu chaque fichier avec la bibliothèque standard Python :

| | JSON | XML équivalent |
|---|---|---|
| Taille du fichier | 21,1 Mo | 24,5 Mo (+16 %) |
| Temps de lecture | 0,26 s | 0,77 s (environ 3 fois plus long) |

La lecture du XML ne comprend même pas la reconversion des types (voir 2.2), qui alourdirait encore son traitement. L'écart vient surtout des balises fermantes : chaque nom de champ est écrit deux fois en XML, une seule fois en JSON.

### 2.4 Structure hiérarchique simple et lisible

Notre modèle est naturellement imbriqué : un utilisateur a des sessions, et chaque session contient des traces. JSON représente cette imbrication avec des objets `{ }` et des listes `[ ]`.

XML impose en plus des choix de conception sans réponse évidente : faut-il mettre une information en attribut ou en élément ? Comment représenter une liste ? Comment noter une valeur absente ?

### 2.5 Format natif du web, pour la visualisation

L'étape 5 de notre chaîne est une interface de visualisation (tableau de bord). JSON est le format natif de JavaScript :
- les bibliothèques de graphiques (Chart.js, D3.js, Plotly) le lisent directement ;
- les API web l'utilisent par défaut.

Le même format sert donc de l'étape 2 jusqu'à l'affichage, sans conversion intermédiaire.

### 2.6 Compatibilité avec les outils d'analyse

Les outils d'analyse de données lisent JSON directement :
- `pandas.json_normalize()` transforme les traces en tableau en une ligne ;
- MongoDB, Elasticsearch et la plupart des outils de BI l'importent nativement.

## 3. Ce que XML aurait apporté

XML offre des avantages réels, mais ils ne sont pas décisifs pour notre chaîne :

- **Validation formelle par schéma (XSD).** Elle garantit que le fichier respecte une structure. JSON dispose d'un équivalent, *JSON Schema*, que nous pourrons ajouter si nécessaire.
- **Langages de requête et de transformation (XPath, XSLT).** Ils sont utiles quand plusieurs systèmes s'échangent et transforment des documents. Chez nous, un seul programme produit le modèle et un seul le lit : la manipulation se fait directement en Python.
- **Documents à contenu mixte** (texte balisé, comme du XHTML). Notre modèle ne contient que des données structurées, ce cas ne nous concerne pas.

## 4. Conclusion

JSON correspond mieux à notre chaîne de traitement, pour quatre raisons :
- il se charge en une instruction dans le moteur Python ;
- il conserve les types de données nécessaires aux calculs ;
- il est plus léger et plus rapide à lire que l'XML équivalent ;
- il est directement exploitable par la future interface web.

Les points forts de XML (validation, transformations) ne correspondent pas à nos besoins. La validation reste possible en JSON grâce à JSON Schema.
