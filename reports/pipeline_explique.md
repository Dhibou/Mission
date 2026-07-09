# Guide simple : du dataset jusqu'à l'application

Ce document explique, étape par étape et en langage simple, tout le chemin parcouru
par les données dans ce projet :

1. Comment le dataset est importé et préparé pour **Power BI**
2. Comment les **deux modèles IA** sont entraînés
3. Comment on **choisit le meilleur modèle** à partir de ses statistiques
4. Comment ce modèle est **intégré dans l'application** (Streamlit et React/FastAPI)

Aucune connaissance technique poussée n'est supposée : chaque terme un peu technique
est expliqué la première fois qu'il apparaît.

---

## Vue d'ensemble (le chemin complet en un coup d'œil)

```
data/raw/dataset.csv   (le fichier brut, 1470 employés, 35 colonnes)
        │
        │  src/data_prep.py  (nettoyage)
        ▼
   ┌─────────────────────────────┬─────────────────────────────┐
   │                              │
data/processed/cleaned.csv    data/processed/encoded.csv
(version "lisible", pour la BI)  (version "chiffrée", pour l'IA)
   │                              │
   │ src/build_warehouse.py       │ src/train_model.py
   ▼                              ▼
Entrepôt de données           Random Forest  vs  Gradient Boosting
(PostgreSQL, schéma en étoile)     │                    │
   │                              └────────┬───────────┘
   ▼                                       ▼
 Power BI                        On garde le meilleur (recall)
 (tableaux de bord)                        │
                                            ▼
                                  models/attrition_model.pkl
                                  models/scaler.pkl
                                            │
                          ┌─────────────────┴──────────────────┐
                          ▼                                     ▼
                  Application Streamlit                Application React + FastAPI
                  (app/streamlit_app.py)                (frontend/ + api/main.py)
```

Il y a donc **deux dérivés du même fichier brut** : un pour la BI (Power BI), un pour
l'IA (les modèles). C'est volontaire — Power BI a besoin de colonnes lisibles
("Sales", "Yes", "Married"...) pour faire des graphiques compréhensibles, alors que
les modèles IA ont besoin de nombres uniquement.

---

## Partie 1 — Importer le dataset dans Power BI

### 1.1 Nettoyage (avant même de parler de Power BI)

Le fichier brut passe d'abord par `src/data_prep.py`, qui :
- supprime les doublons et les lignes avec des valeurs manquantes (ici il n'y en avait
  aucune, mais le contrôle est fait quand même),
- retire les colonnes inutiles : `EmployeeCount`, `Over18`, `StandardHours` (la même
  valeur pour tout le monde, donc aucune information), et `EmployeeNumber` (un simple
  identifiant, pas une caractéristique).

Résultat : `data/processed/cleaned.csv` — c'est ce fichier, **avec des colonnes encore
lisibles** (`Department = "Sales"`, `Attrition = "Yes"`), qui sert de point de départ à
l'entrepôt de données.

### 1.2 L'ETL : Extract → Transform → Load

"ETL" veut dire **Extract, Transform, Load** : extraire les données, les transformer
dans une nouvelle structure, puis les charger dans leur destination finale. C'est le
rôle du script `src/build_warehouse.py`.

**Extract** — le script lit `cleaned.csv` et donne à chaque employé un numéro unique
(`EmployeeKey`), qui servira de clé pour relier les tables entre elles plus tard.

**Transform** — c'est l'étape la plus importante : on transforme un grand tableau plat
(une seule table avec 30+ colonnes) en un **schéma en étoile** :

- Une **table de faits** (`FactAttrition`) : une ligne par employé, avec toutes les
  mesures numériques (salaire, âge, ancienneté...) et un indicateur `AttritionFlag`
  (0 ou 1) qui dit s'il est parti ou non.
- Six **tables de dimensions**, une par catégorie qu'on veut pouvoir filtrer/regrouper
  dans Power BI : `DimDepartment`, `DimJobRole`, `DimEducationField`,
  `DimMaritalStatus`, `DimGender`, `DimBusinessTravel`.

Pourquoi séparer comme ça plutôt que de tout garder dans un seul tableau ? C'est le
principe classique de la BI (le "schéma en étoile") : la table de faits reste petite et
rapide à interroger, et chaque dimension peut être filtrée/regroupée facilement dans
Power BI (par exemple : "taux de départ par département"). C'est la même logique qu'un
tableau Excel avec plusieurs onglets reliés entre eux, plutôt qu'un unique onglet
géant.

**Load** — le script écrit toutes ces tables à deux endroits :
- dans une base **PostgreSQL** (`attrition_dw`), qui est l'entrepôt de données
  "officiel" du projet — c'est ce à quoi Power BI se connecte,
- en copie **CSV** dans `data/warehouse/csv/` (une sauvegarde pratique, ouvrable dans
  Excel, mais ce n'est pas la source que Power BI utilise).

Il y a aussi une table `StagingEmployee` : c'est simplement `cleaned.csv` tel quel,
chargé dans PostgreSQL pour garder une trace brute — **elle n'est pas reliée aux
autres tables**, elle sert juste de sauvegarde/traçabilité.

Pour lancer cette étape :
```
py src/build_warehouse.py
```

### 1.3 Connexion à Power BI

Une fois l'entrepôt rempli dans PostgreSQL, Power BI Desktop s'y connecte directement
(connecteur PostgreSQL natif, pas besoin d'installer un pilote à part) :

1. Power BI Desktop → Accueil → Obtenir des données → **Base de données PostgreSQL**.
2. Serveur `localhost:5432`, base `attrition_dw`.
3. On importe les 7 tables du schéma en étoile (pas `StagingEmployee`).
4. Dans la vue "Modèle" de Power BI, on relie chaque dimension à `FactAttrition` sur sa
   clé (`DepartmentKey`, `JobRoleKey`, etc.) — Power BI détecte généralement ces liens
   tout seul.
5. On crée des mesures simples (langage DAX), par exemple :
   ```
   Attrition Rate = AVERAGE(FactAttrition[AttritionFlag])
   ```
   Comme `AttritionFlag` vaut 0 ou 1, sa moyenne donne directement un **pourcentage de
   départs**.

Le détail complet (tous les visuels à construire, la publication sur app.powerbi.com,
etc.) est déjà écrit dans `reports/powerbi_guide.md` — ce document-ci ne fait que
résumer *pourquoi* chaque étape existe.

---

## Partie 2 — Entraîner les deux modèles IA

### 2.1 Le fichier de départ : `encoded.csv`

Contrairement à Power BI, un modèle IA ne comprend pas le texte ("Sales", "Married"...)
— il ne travaille qu'avec des nombres. `data_prep.py` produit donc une deuxième
version du fichier nettoyé :

- `Attrition` ("Yes"/"No") devient `1`/`0`.
- Chaque colonne catégorielle (Department, JobRole, MaritalStatus...) est transformée
  en plusieurs colonnes de 0/1, une par catégorie possible — c'est ce qu'on appelle le
  **one-hot encoding**. Par exemple, `Department` devient
  `Department_Sales` (0 ou 1), `Department_Human Resources` (0 ou 1), etc.

Résultat : `data/processed/encoded.csv`, uniquement des nombres, prêt pour l'entraînement.

### 2.2 Séparer les données : entraînement vs test

`src/train_model.py` commence par séparer les 1470 employés en deux groupes,
**au hasard mais de façon reproductible** :
- **80% (≈1176 employés)** pour entraîner les modèles,
- **20% (≈294 employés)** mis de côté, jamais vus pendant l'entraînement, pour évaluer
  les modèles ensuite de façon honnête.

C'est indispensable : si on évaluait le modèle sur les données qu'il a déjà vues, il
aurait l'air excellent même s'il avait juste "appris par cœur" — la seule vraie mesure
de qualité est la performance sur des employés qu'il n'a jamais rencontrés.

### 2.3 Mise à l'échelle des variables (StandardScaler)

Avant l'entraînement, les colonnes numériques (âge, salaire, distance domicile-travail...)
sont "mises à l'échelle" avec un `StandardScaler` : chaque colonne est transformée pour
avoir une moyenne de 0 et un écart-type de 1. Concrètement, ça évite qu'une colonne
avec de grandes valeurs (le salaire, qui va jusqu'à 20000) n'écrase artificiellement une
colonne avec de petites valeurs (la satisfaction, entre 1 et 4).

*Remarque honnête* : pour les deux modèles utilisés ici (Random Forest et Gradient
Boosting), qui fonctionnent par une série de seuils ("si le salaire est inférieur à
X..."), cette mise à l'échelle ne change en théorie pas leurs décisions — un seuil
reste un seuil, qu'on multiplie les valeurs ou non. Elle est appliquée quand même car
c'est une étape standard attendue du pipeline, et elle serait indispensable pour
d'autres types de modèles (régression logistique, kNN...). Le "scaler" est sauvegardé
(`models/scaler.pkl`) pour être réappliqué de façon identique à chaque nouvelle
prédiction.

### 2.4 Gérer le déséquilibre des classes

Dans le dataset, seulement **16.1% des employés sont partis** (`Attrition = Yes`). Un
modèle entraîné naïvement aurait tendance à toujours prédire "non, il ne part pas" —
ce qui donnerait 84% de bonnes réponses tout en étant complètement inutile (il ne
détecterait jamais personne à risque).

Pour corriger ça, chaque exemple d'employé qui *est parti* reçoit un poids plus
important pendant l'entraînement (le modèle est "puni" plus fort s'il se trompe sur
ces cas-là) :
- Random Forest : option intégrée `class_weight="balanced"`.
- Gradient Boosting : n'a pas cette option intégrée, donc le même rééquilibrage est
  appliqué manuellement via `sample_weight` — le résultat est équivalent, pour que la
  comparaison entre les deux modèles reste juste.

### 2.5 Les deux modèles

| Modèle | Comment il fonctionne, en une phrase |
|---|---|
| **Random Forest** (« forêt aléatoire ») | Construit une centaine d'arbres de décision différents, chacun sur un sous-échantillon aléatoire des données, puis fait voter tous les arbres ensemble pour la décision finale. |
| **Gradient Boosting** | Construit les arbres un par un, chaque nouvel arbre étant entraîné spécifiquement pour corriger les erreurs des arbres précédents. |

Les deux sont des familles de modèles "à arbres", bien adaptées à ce genre de données
tabulaires (colonnes mélangeant nombres et catégories), et robustes aux valeurs
extrêmes (utile ici : les hauts salaires/anciennetés sont des valeurs "extrêmes" mais
réelles et informatives, pas des erreurs — voir `reports/report.md`, Phase 2).

Pour lancer l'entraînement :
```
py src/train_model.py
```

---

## Partie 3 — Comment on choisit le meilleur modèle

### 3.1 Les 4 statistiques utilisées

Une fois chaque modèle entraîné, il est évalué sur les 20% d'employés jamais vus
(le jeu de test). Quatre statistiques sont calculées :

| Statistique | Ce qu'elle mesure, simplement |
|---|---|
| **Accuracy** (exactitude) | % de prédictions correctes au total (départs + non-départs confondus). Trompeuse ici à cause du déséquilibre — voir plus bas. |
| **Precision** (précision) | Parmi tous les employés que le modèle a signalés "à risque", combien le sont réellement ? |
| **Recall** (rappel) | Parmi tous les employés qui sont réellement partis, combien le modèle en a-t-il détecté ? |
| **F1-score** | Une moyenne équilibrée entre precision et recall, en un seul chiffre. |

### 3.2 Pourquoi le recall est la statistique la plus importante ici

C'est le choix le plus important du projet, donc il mérite d'être expliqué : dans un
contexte RH, **rater un employé qui va réellement partir coûte bien plus cher** que de
signaler par erreur quelqu'un qui, finalement, restera. Dans le premier cas, l'entreprise
perd un employé sans avoir rien pu faire ; dans le second cas, RH fait un entretien de
rétention "pour rien" — gênant, mais peu coûteux.

C'est pour ça qu'on privilégie le **recall** (rappel) : la capacité du modèle à
détecter un maximum de départs réels, quitte à avoir quelques fausses alertes en plus.
L'accuracy seule serait un mauvais critère de choix : un modèle qui prédit "personne ne
part" obtiendrait 83.9% d'accuracy (le taux de non-départs dans le dataset) tout en
étant totalement inutile pour RH.

### 3.3 Les résultats réels (`models/metrics.json`)

| Modèle | Accuracy | Precision | Recall | F1-score |
|---|---|---|---|---|
| Random Forest | 83.7% | 48.5% | **34.0%** | 40.0% |
| **Gradient Boosting** | 80.6% | 40.7% | **46.8%** | 43.6% |

Random Forest a une meilleure accuracy — mais c'est justement le piège décrit plus
haut : il détecte seulement 34% des départs réels. Gradient Boosting a une accuracy
légèrement plus basse, mais **détecte 46.8% des départs réels**, nettement plus.

### 3.4 La règle de sélection

`src/train_model.py` applique une règle simple et automatique (`select_best()`) :
> Garder le modèle avec le **meilleur recall** sur la classe "Attrition = Yes" ;
> en cas d'égalité, départager par l'accuracy.

Avec les chiffres ci-dessus, **Gradient Boosting gagne** (46.8% > 34.0%) et devient le
modèle déployé.

Le script sauvegarde alors trois fichiers dans `models/` :
- `attrition_model.pkl` → **le modèle gagnant** (Gradient Boosting), celui réellement
  utilisé pour les prédictions dans l'application,
- `attrition_model_random_forest.pkl` et `attrition_model_gradient_boosting.pkl` →
  **les deux modèles individuellement**, gardés pour la fonctionnalité "comparer les
  deux modèles" dans l'application (voir Partie 4),
- `scaler.pkl` → le `StandardScaler` entraîné à l'étape 2.3, pour transformer les
  nouvelles données exactement comme celles d'entraînement.

---

## Partie 4 — Intégration dans l'application

Les fichiers `.pkl` produits ci-dessus (des modèles déjà entraînés, figés) sont ensuite
**chargés tels quels** par les deux applications — aucun ré-entraînement n'a lieu au
moment de l'utilisation, une prédiction ne prend que quelques millisecondes.

### 4.1 Application Streamlit (le livrable officiel)

`app/streamlit_app.py` charge directement `models/attrition_model.pkl` et
`models/scaler.pkl` au démarrage (fonctions `get_model()` / `get_scaler()`). Comme ces
fichiers sont commités dans le dépôt Git, l'application fonctionne de façon autonome
une fois déployée sur Streamlit Cloud — pas besoin de ré-entraîner quoi que ce soit sur
le serveur de déploiement.

Quand un utilisateur remplit le formulaire de prédiction :
1. Les valeurs saisies sont converties dans le même format que `encoded.csv`
   (`build_model_input`, dans `src/predict_utils.py`).
2. Elles sont mises à l'échelle avec le même `scaler.pkl` qu'à l'entraînement
   (`scale_model_input`).
3. Le modèle donne une probabilité de départ (`model.predict_proba`).
4. Cette probabilité alimente ensuite tout le reste de l'affichage : le score de
   risque, le graphique SHAP ("pourquoi ce résultat ?"), les recommandations de
   rétention, le classement des employés à risque, etc.

### 4.2 Application React + FastAPI (l'outil bonus)

Même logique, côté API cette fois : `api/main.py` charge les mêmes fichiers
`attrition_model.pkl` / `scaler.pkl` (plus les deux modèles individuels, pour la
comparaison) une seule fois au démarrage du serveur FastAPI, puis les réutilise pour
chaque requête reçue.

Le frontend React (`frontend/`) n'a lui-même **aucune logique IA** — il envoie le
formulaire rempli par l'utilisateur à l'API (`POST /predict`), reçoit un résultat déjà
calculé (JSON), et l'affiche. C'est exactement la même séparation que côté Streamlit :
un seul endroit calcule les prédictions (`predict_utils.py`, partagé par les deux
applications), chaque interface se contente de l'afficher différemment.

| Fonctionnalité | Endpoint API | Utilisé par |
|---|---|---|
| Prédiction simple | `POST /predict` | Streamlit + React |
| Comparer les 2 modèles | `POST /predict/compare` | Streamlit + React |
| Analyse what-if | (calcul direct) | Streamlit + React |
| Explication SHAP (un employé) | `POST /predict/shap` | Streamlit + React |
| Importance globale (SHAP) | `GET /predict/shap/global` | Streamlit + React |

### 4.3 Ce qui ne change jamais

Que ce soit Streamlit ou React/FastAPI, **le modèle utilisé pour la vraie décision de
production est toujours `attrition_model.pkl` (Gradient Boosting)** — c'est celui
choisi en Partie 3. Le Random Forest reste accessible uniquement pour la fonctionnalité
de comparaison côte-à-côte, jamais comme modèle "par défaut".

---

## Résumé en une phrase par étape

1. Le fichier brut est nettoyé une fois, puis dérivé en deux versions : une lisible
   (pour Power BI) et une chiffrée (pour l'IA).
2. La version lisible est transformée en schéma en étoile et chargée dans PostgreSQL,
   que Power BI vient interroger directement.
3. La version chiffrée sert à entraîner deux modèles (Random Forest, Gradient
   Boosting), avec mise à l'échelle des variables et rééquilibrage des classes.
4. On compare leurs statistiques sur des données jamais vues, et on garde celui qui
   détecte le mieux les départs réels (le recall) — ici, Gradient Boosting.
5. Ce modèle gagnant, déjà entraîné, est simplement chargé et réutilisé par les deux
   applications (Streamlit et React/FastAPI) pour produire des prédictions instantanées.
