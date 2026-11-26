# Règles de calcul de l'indicateur de décrochage scolaire

Ce document décrit les règles appliquées par le moteur (`moteur.py`) pour calculer l'indicateur de décrochage de chaque étudiant à partir du modèle de données `modele_donnees_moteur.json`.

## 1. Indicateur final

L'indicateur est un pourcentage de **décrochage** : **0 % = étudiant assidu**, **100 % = décrochage total**.

Il combine trois indices exprimés en pourcentage d'**assiduité** : **100 % = objectif pleinement atteint**, **0 % = aucune assiduité**. Comme les indices et l'indicateur sont orientés en sens inverse, chaque indice est inversé (100 − indice) dans la formule :

```
Indicateur = (a × (100 − F) + b × (100 − R) + c × (100 − D)) / (a + b + c)
```

Exemple avec l'étudiant `shernu` (F = 43,9 %, R = 3,2 %, D = 0,0 %) :

```
(0,4 × (100 − 43,9) + 0,3 × (100 − 3,2) + 0,3 × (100 − 0,0)) / 1,0
= 22,44 + 29,04 + 30,00 = 81,5 %  → Décrochage total
```

| Coefficient | Indice | Valeur | Justification |
|---|---|---|---|
| **a** | F — Fréquence et régularité de connexion | **0,4** | Indice le plus discriminant : il varie de 9,0 % à 92,9 % selon les étudiants |
| **b** | R — Taux d'activité | **0,3** | |
| **c** | D — Pluralité des interlocuteurs | **0,3** | |

Chaque indice est un score d'assiduité compris entre 0 et 1, exprimé en pourcentage :

```
Indice (%) = 100 × score d'assiduité
```

### Niveaux d'interprétation

| Indicateur | Niveau | Interprétation |
|---|---|---|
| 0 à 20 % | 1 | Pas de décrochage, élève sérieux |
| 20 à 40 % | 2 | Perte d'assiduité |
| 40 à 60 % | 3 | Décrochage menaçant |
| 60 à 80 % | 4 | Décrochage imminent |
| 80 à 100 % | 5 | Décrochage total |

La borne haute de chaque intervalle appartient au niveau suivant : un étudiant à 20,0 % est classé en « Perte d'assiduité ».

## 2. Indice F — Fréquence et régularité de connexion

**Règle.** Un étudiant doit effectuer au moins **1 session de 10 minutes par semaine**.

**Calcul.**
1. La période d'étude est découpée en semaines, du lundi au dimanche (14 semaines, du 12/02/2009 au 11/05/2009).
2. Chaque session compte pour `min(durée / 10 min, 1)` : une session de 5 minutes compte pour une demi-session, une session de 45 minutes pour une session.
3. Pour chaque semaine : `score = min(sessions équivalentes / 1, 1)`. Deux sessions de 5 minutes suffisent donc à atteindre l'objectif.
4. Score d'assiduité F = moyenne des scores de toutes les semaines.

**Régularité.** Une semaine sans connexion vaut 0. Un étudiant très actif sur quelques semaines puis absent est donc pénalisé autant qu'un étudiant peu actif toute la période.

| Seuil | Valeur |
|---|---|
| Sessions attendues par semaine | 1 |
| Durée d'une session complète | 10 minutes |

## 3. Indice R — Taux d'activité

**Règle.** Un étudiant doit lire les messages récents et répondre aux messages qui le sollicitent.

R est la moyenne de deux sous-indices de même poids.

### 3.1 Lecture des messages récents (poids 1)

- **Messages à lire** : les messages écrits par d'autres participants, dans les forums que l'étudiant fréquente.
- **Message lu** : l'étudiant a affiché le message, ou le fil de discussion qui le contient, dans les **7 jours** suivant sa publication.
- `Taux de lecture = messages lus dans le délai / messages à lire`

### 3.2 Réponse aux sollicitations (poids 1)

- La base de données ne contient pas de système de tag. Un étudiant est donc considéré comme **sollicité** lorsqu'un autre participant répond directement à l'un de ses messages.
- **Sollicitation traitée** : l'étudiant a ensuite répondu à ce message ou l'a cité.
- `Taux de réponse = sollicitations traitées / sollicitations reçues`
- Un étudiant jamais sollicité n'est pas pénalisé : ce sous-indice est alors ignoré.

### 3.3 Règle écartée : une question par session

La règle « poser au moins une question par session » a été **désactivée** (poids 0).

Les sessions sont courtes (8 à 14 minutes en moyenne) et nombreuses, car une nouvelle session commence à chaque connexion. Même l'étudiant le plus actif pose 0,13 question par session : cette règle pénalisait tous les étudiants sans les distinguer entre eux. Le nombre de questions posées reste indiqué dans les résultats, à titre d'information.

| Seuil | Valeur |
|---|---|
| Délai de lecture d'un message récent | 7 jours |
| Sollicitations auxquelles répondre | 100 % |
| Questions par session | règle désactivée |

## 4. Indice D — Pluralité des interlocuteurs

**Règle.** Un étudiant doit échanger avec un nombre suffisant de camarades, et pas seulement avec un petit groupe d'amis.

- **Interlocuteur** : camarade à qui l'étudiant a répondu ou dont il a cité un message.
- Le seuil dépend de la taille de la classe :

| Taille de la classe | Interlocuteurs attendus |
|---|---|
| Moins de 20 étudiants | **5** |
| 20 étudiants ou plus | **30 %** des camarades (arrondi au supérieur) |

- `Score d'assiduité D = min(nombre d'interlocuteurs / seuil, 1)`

Notre classe compte **17 étudiants** : le seuil appliqué est donc **5 interlocuteurs**.

## 5. Données prises en compte

- **Source** : table `transition` de la base `e2202507`. Elle compte 26 246 traces, du 12/02/2009 au 11/05/2009.
- **Session** : une session commence à chaque connexion, ou après 30 minutes d'inactivité.
- **Comptes exclus** :
  - `admin` : administrateur de la plateforme ;
  - `guest` et `insauser1` : comptes de test ;
  - `madeth`, `ntricoit` et `sebastien` : de 2 à 31 traces seulement, probablement pas des étudiants de la promotion.

  Les messages de ces comptes restent dans le référentiel des messages, pour que les fils de discussion restent complets. En revanche, ces comptes ne sont jamais comptés comme interlocuteurs.
- **Types d'actions** :

| Type | Actions |
|---|---|
| Actives | poster un message, répondre, citer, déposer un fichier |
| Passives | afficher un message, un fil ou une structure, faire défiler la page, télécharger un fichier |
| Connexion | se connecter |

## 6. Résultats obtenus avec ces règles

| Indice (assiduité) | Moyenne de la classe |
|---|---|
| F | 62,1 % |
| R | 30,6 % |
| D | 71,8 % |
| **Indicateur de décrochage** | **44,4 %** |

| Niveau | Nombre d'étudiants |
|---|---|
| Pas de décrochage | 3 |
| Perte d'assiduité | 5 |
| Décrochage menaçant | 5 |
| Décrochage imminent | 2 |
| Décrochage total | 2 |

## 7. Limites

- **Contenu des messages.** La base n'enregistre pas le texte des messages : on ne peut pas savoir si un message est une question, ni détecter un « @tag ».
- **Temps de connexion.** La durée d'une session va de la première à la dernière action. Le temps passé à lire après la dernière action n'est pas mesuré.
- **Classe unique.** Tous les étudiants sont considérés comme une seule classe. S'ils sont en réalité répartis en groupes, l'indice D devrait être calculé par groupe.
- **Seuils et coefficients.** Ce sont des choix de l'équipe, ajustables dans `moteur.py`. Ils ne sont pas validés sur des cas réels de décrochage.
