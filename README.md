# BookWorld – Pipeline de données et API REST

Projet réalisé dans le cadre du titre RNCP 37827 (Développeur en intelligence artificielle).

BookWorld est une entreprise fictive de vente de livres en ligne, dont les données sont dispersées entre plusieurs sources. Ce projet construit un pipeline qui :

1. **collecte** les données de 4 sources : un fichier CSV de ventes, une base SQLite de référentiels, le site [books.toscrape.com](https://books.toscrape.com/) (scraping de la première page) et l'API de taux de change [Frankfurter](https://frankfurter.dev/) ;
2. **nettoie, enrichit et agrège** les ventes par pays, avec un chiffre d'affaires en livres et en euros avant et après remise;
3. **charge** le résultat dans une base SQLite finale, sans aucune donnée personnelle ;
4. **expose** l'indicateur des ventes par pays via une API REST protégée par token.

---

## Prérequis

- Python 3.12 ou supérieur (projet développé avec Python 3.14)
- Git
- Les deux fichiers sources fournis par l'organisme de formation : `sales_raw.csv` et `bookworld_reference.db`
- Une connexion Internet (scraping du catalogue et récupération du taux de change)

---

## Installation

### 1. Cloner le dépôt

Par HTTPS :

```bash
git clone https://github.com/manonborgeot/bookworld-pipeline.git
cd bookworld-pipeline
```

Ou par SSH, si une clé SSH est configurée sur votre compte GitHub ([documentation GitHub](https://docs.github.com/fr/authentication/connecting-to-github-with-ssh)) :

```bash
git clone git@github.com:manonborgeot/bookworld-pipeline.git
cd bookworld-pipeline
```

### 2. Créer et activer l'environnement virtuel

Windows (PowerShell) :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

> Sous Windows, si l'activation est refusée (« l'exécution de scripts est désactivée »), exécutez une fois `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, puis relancez la commande d'activation.

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Ajouter les fichiers sources

Les fichiers sources **ne sont pas versionnés** dans ce dépôt : le CSV des ventes contient des données personnelles (noms et prénoms des clients), qui ne doivent pas être publiées. Placez les deux fichiers fournis dans un dossier `data/` à la racine du projet :

```
bookworld-pipeline/
└── data/
    ├── sales_raw.csv
    └── bookworld_reference.db
```

---

## Exécuter le pipeline

Avec l'environnement virtuel activé, depuis la racine du projet :

```bash
python pipeline.py
```

Le pipeline peut aussi être lancé depuis un autre dossier, en indiquant le chemin du fichier (par exemple `python bookworld-pipeline/pipeline.py`) : les chemins des fichiers sources, du schéma et de la base finale sont construits à partir de l'emplacement de `pipeline.py`.

Le pipeline crée (ou recrée) la base finale `bookworld_final.db` à la racine du projet. Il peut être relancé autant de fois que nécessaire : la base est entièrement reconstruite à chaque exécution.

Exemple de sortie :

```
Démarrage du pipeline BookWorld
  Ventes extraites : 240 lignes
  Référentiels extraits : 10 pays, 3 canaux actifs
  20 livres récupérés en ligne
  Le taux de change de GBP vers EUR était de 1.1977 le 2026-12-01
  Transformation terminée
  Table countries : 11 lignes chargées
  Table channels : 3 lignes chargées
  Table exchange_rates : 1 lignes chargées
  Table catalogue : 20 lignes chargées
  Table sales : 240 lignes chargées
  Table sales_by_country : 8 lignes chargées
Pipeline terminé : base finale créée.
```

En cas de problème, le pipeline s'arrête, indique l'étape en cause et renvoie un code de sortie 1 :

```
ÉCHEC du pipeline pendant l'étape « extraction des ventes » : [Errno 2] No such file or directory: '…/data/sales_raw.csv'
```

Les contrôles qui arrêtent le pipeline :

- fichier source ou schéma absent ; site ou API inaccessible ; aucun livre trouvé sur la page ;
- `order_id` en double dans les ventes ;
- titre ou code pays en double dans un référentiel (jointures vérifiées avec `validate`) ;
- vente dont le titre n'a pas de prix dans le catalogue ;
- code pays absent du référentiel et de la table de corrections `CORRECTIONS` ;
- au chargement, toute ligne qui ne respecte pas une clé primaire ou étrangère de la base finale.

---

## Lancer l'API

> Le pipeline doit avoir été exécuté au moins une fois : l'API lit la base `bookworld_final.db`.

### 1. Configurer le token d'authentification

L'API est protégée par un token secret, lu dans un fichier `.env` qui n'est **jamais versionné**.

Copiez le modèle fourni :

Windows (PowerShell)
```powershell

Copy-Item .env.example .env
```
macOS / Linux
```bash

cp .env.example .env
```

Générez un token aléatoire :

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Ouvrez le fichier `.env` et remplacez la valeur factice par le token généré :

```
BOOKWORLD_API_TOKEN=votre_token_genere
```

### 2. Démarrer le serveur

```bash
uvicorn api:app --reload
```

L'API est alors accessible à l'adresse `http://127.0.0.1:8000`. Pour l'arrêter : `Ctrl+C`.

Depuis un autre dossier, indiquez à uvicorn où se trouve `api.py` avec l'option `--app-dir` :

```bash
uvicorn api:app --app-dir bookworld-pipeline --reload
```

La base finale et le fichier `.env` sont recherchés à côté de `api.py`, quel que soit le dossier de lancement.

> Le fichier `.env` est lu au démarrage de l'API : après toute modification du token, arrêtez puis relancez le serveur.

### 3. Utiliser le token

Le token doit être envoyé dans l'en-tête HTTP `X-API-Key` de chaque requête vers un endpoint protégé.

**Depuis la documentation interactive** : ouvrez `http://127.0.0.1:8000/docs`, cliquez sur **Authorize** (cadenas en haut à droite), collez votre token, puis testez les endpoints avec **Try it out**.

**En ligne de commande** :

```powershell
# Windows (PowerShell) : utiliser curl.exe
curl.exe -H "X-API-Key: votre_token" http://127.0.0.1:8000/sales-by-country
```

```bash
# macOS / Linux
curl -H "X-API-Key: votre_token" http://127.0.0.1:8000/sales-by-country
```

---

### 4. Endpoints

| Méthode | Endpoint | Authentification | Description |
|---|---|---|---|
| GET | `/health` | Non | Indique si l'API fonctionne et si la base finale est lisible |
| GET | `/sales-by-country` | **Oui** (token) | Renvoie les ventes agrégées par pays, triées par chiffre d'affaires décroissant |

**`GET /health`**

- `200` : `{"status": "ok", "database": "disponible", "countries": 8}`
- `503` : la base finale est absente, illisible ou vide (relancer `python pipeline.py`)

`/health` ouvre la base en lecture seule et interroge la table `sales_by_country` : il vérifie que les données sont réellement disponibles, et pas seulement que le fichier existe.

**`GET /sales-by-country`**

- `200` : liste des pays au format JSON (exemple ci-dessous)
- `401` : token absent ou invalide
- `500` : token non configuré côté serveur (fichier `.env` absent ou incomplet)
- `503` : la base finale est introuvable

Exemple de réponse (extrait, valeurs en euros variables selon le taux du jour) :

```json
[
  {
    "country_code": "DE",
    "country_name": "Germany",
    "total_orders": 40,
    "total_quantity": 110,
    "total_revenue_gbp": 4014.70,
    "total_revenue_eur": 4808.81,
    "total_gross_revenue_gbp": 4377.65,
    "total_gross_revenue_eur": 5243.55
  }
]
```

`total_revenue_*` correspond au chiffre d'affaires **net après remise** ; `total_gross_revenue_*` au chiffre d'affaires brut.

> Ouvrir directement `http://127.0.0.1:8000/sales-by-country` dans la barre d'adresse du navigateur renvoie une erreur 401 : le navigateur n'envoie pas l'en-tête `X-API-Key`. Utilisez la page `/docs` ou une commande `curl`.

## Structure du projet

| Fichier / dossier | Rôle |
|---|---|
| `pipeline.py` | Pipeline complet : extraction des 4 sources, transformation et contrôles qualité, chargement de la base finale |
| `schema_final.sql` | Structure de la base finale : 6 tables (modèle en étoile), clés primaires et étrangères |
| `queries.sql` | Requêtes SQL d'extraction (base de référence) et exemple de requête d'analyse (base finale) |
| `api.py` | API REST (FastAPI) : endpoints `/health` et `/sales-by-country`, authentification par token |
| `requirements.txt` | Dépendances Python du projet |
| `.env.example` | Modèle du fichier de configuration du token (à copier en `.env`) |
| `.gitignore` | Fichiers exclus du dépôt : données sources, bases générées, secrets, environnement virtuel |
| `notebooks/01_exploration.ipynb` | Exploration des sources et mise au point des transformations |
| `notebooks/02_analyses.ipynb` | Analyses complémentaires sur la base finale (lecture seule) : panier moyen, graphiques de la soutenance |
| `data/` | Fichiers sources, à ajouter manuellement (non versionnés) |
| `bookworld_final.db` | Base finale, générée par `pipeline.py` (non versionnée) |
| `docs/` | Présentation de soutenance et graphiques |

### Base finale

| Table | Contenu |
|---|---|
| `countries` | Pays (code, nom, devise) |
| `channels` | Canaux de vente actifs |
| `exchange_rates` | Taux de change GBP → EUR utilisé, avec sa date |
| `catalogue` | Livres (identifiant, titre, prix en GBP et en EUR) |
| `sales` | Ventes détaillées, sans données personnelles, avec le chiffre d'affaires brut et net |
| `sales_by_country` | Indicateur agrégé par pays, exposé par l'API |

---

## Choix et limites

- **RGPD** : les noms et prénoms des clients ne sont jamais chargés par le pipeline (lecture sélective des colonnes du CSV) ; ils n'apparaissent dans aucune table de la base finale.
- **Taux de change** : un taux unique, celui du jour d'exécution, est appliqué à tous les prix. Le chiffre d'affaires en euros varie donc d'une exécution à l'autre ; le taux et sa date sont conservés dans la table `exchange_rates`.
- **Qualité des données** : les codes pays absents du référentiel sont complétés à partir de la table `CORRECTIONS` (aujourd'hui NL, 19 commandes), uniquement s'ils manquent : si le référentiel est corrigé à la source, il l'emporte. Tout autre code inconnu arrête le pipeline avec un message clair. Les jointures sont vérifiées (`validate`) pour qu'un doublon dans un référentiel ne duplique jamais de ventes.
- **Périmètre** : seule la première page du catalogue est scrapée (20 livres), conformément à l'énoncé.

Le détail des choix réalisés est présenté dans le rapport du projet.
