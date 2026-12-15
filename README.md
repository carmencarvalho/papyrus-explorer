# La Chasse aux Papyrus

**Collecter, analyser et explorer un corpus de papyri grecs d'Égypte (VIᵉ siècle) avec Python.**

*English summary below.*

Projet réalisé dans le cadre d'un cours de Master 2 en Traitement Automatique des Langues (INALCO). Il couvre toute la chaîne de traitement d'un corpus : collecte de données sur le web, nettoyage, analyse quantitative, traitement du grec ancien (Unicode, reconnaissance d'entités nommées) et application web d'exploration.

![alt text](image.png)
![alt text](image-1.png)
![alt text](image-2.png)
-->

---

## Le corpus

459 papyri grecs documentaires décrits sur [Trismegistos](https://www.trismegistos.org/), une base de référence pour les textes de l'Antiquité. La plupart viennent de l'**archive de Dioscore d'Aphrodito**, notaire et poète égyptien du VIᵉ siècle.

## Ce que fait le projet

### 1. Web scraping (`scraping.py`)
- Construction des URL à partir des identifiants Trismegistos (TM).
- Extraction avec BeautifulSoup des métadonnées (date, provenance, contenu, publications, collections, archive), du texte grec, des personnes, des lieux et des irrégularités orthographiques.
- Suppression des annotations du site pour ne garder que le texte édité.

> Le site protège ses pages par une vérification anti-robot (erreur 403). L'extraction a donc été développée et testée sur des pages enregistrées manuellement, et le script est limité à quelques pages.

### 2. Analyse du corpus (`corpus_analysis.py`)
- **Nettoyage** : textes non capturés, documents hors sujet, tri.
- **Genres, provenances, dates** : normalisation de dates très hétérogènes (`aboutAD 565?`, `year 26 of Iustinianus: AD 551 Aug 30 - 552 Aug 28`…) en années ou intervalles, et courbe de densité chronologique.
- **Texte grec** : nettoyage des signes éditoriaux et calcul de la proportion de lettres incertaines (lettres pointées, passages reconstitués entre crochets), avec normalisation Unicode (NFD).
- **Reconnaissance d'entités nommées** avec le modèle [UGARIT/grc-ner-bert](https://huggingface.co/UGARIT/grc-ner-bert), évaluée par un F1 strict (la catégorie compte) et un F1 tolérant.
- **Phonétique historique** : extraction automatique des changements de graphie avec `difflib`, à partir des corrections des papyrologues, et graphe des changements avec `networkx`.

### 3. Application web (`streamlit_papyrus.py`)
- Filtres par provenance, par période et recherche d'un mot grec sans tenir compte des accents.
- Fiche de chaque papyrus : date, provenance, personnes, lieux, irrégularités.
- **Noms cliquables** : un clic sur une personne ou un lieu affiche tous les papyri où il apparaît.
- **Texte annoté** : les mots mal orthographiés sont surlignés avec leur forme correcte.
- **Carte** des lieux mentionnés, avec les coordonnées de Trismegistos (TM Geo).

## Résultats principaux
Papyri analysés : 459
Provenance majoritaire : Aphrodito (314 papyri)
Période : essentiellement 500–600 apr. J.-C.
Papyri dont plus d'un tiers du texte est incertain : 177
NER UGARIT, F1 strict / tolérant : 0,41 / 0,56
Changements de graphie extraits : 1 754

**Les changements de graphie les plus fréquents** :

Forme classique → forme du papyrus | Occurrences
ει → ι | 186
ω → ο | 139
ι → ει | 138
ο → ω | 120 
δ → τ | 61 

**Sur le NER** : l'écart entre F1 strict et tolérant vient surtout de confusions de catégorie. *Ἀφροδίτης* (le village d'Aphrodito) est souvent classé comme une personne, la déesse Aphrodite. Le modèle, entraîné sur du grec littéraire, connaît mal les noms égyptiens et les abréviations des documents. La référence elle-même est incomplète : l'empereur Justin, cité dans les formules de datation, n'y figure pas.

## Installation

```bash
git clone https://github.com/carmencarvalho/papyrus-explorer.git
cd papyrus-explorer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

```bash
# Application web (nécessite clean_papyrus-corpus.csv)
streamlit run streamlit_papyrus.py

# Analyse complète du corpus (nécessite papyrus_corpus.csv) ;
# le passage du modèle NER sur tout le corpus prend du temps)
python corpus_analysis.py

# Scraping (limité à quelques pages, voir plus haut)
python scraping.py
```

## Structure

```
├── scraping.py               # Partie 1 : collecte des données
├── corpus_analysis.py        # Partie 2 : analyse du corpus
├── streamlit_papyrus.py      # Partie 3 : application web
├── requirements.txt
├── papyrus_metadata.csv      # liste des papyri à collecter
├── papyrus_corpus.csv        # corpus brut
└── clean_papyrus-corpus.csv  # corpus nettoyé, utilisé par l'application
```

## Limites

- Le scraping complet est impossible à cause de la protection anti-robot du site.
- Seules les villes principales sont placées sur la carte ; les petits villages n'ont pas de coordonnées dans le projet.
- La recherche des noms se fait sur la forme exacte : *Διόσκορος* (nominatif) et *Διοσκόρου* (génitif) ne sont pas regroupés. Une lemmatisation permettrait de le faire.

## Sources et crédits

- Données : [Trismegistos](https://www.trismegistos.org/) (KU Leuven). Les données restent la propriété de leurs auteurs ; consultez les conditions d'utilisation du site avant toute réutilisation.
- Modèle NER : [UGARIT/grc-ner-bert](https://huggingface.co/UGARIT/grc-ner-bert).

---

## English summary

**Collecting, analysing and exploring a corpus of 459 Greek documentary papyri from 6th-century Egypt**, mostly from the archive of Dioscorus of Aphrodito, with data from Trismegistos.

- **Web scraping** of metadata, Greek text, people, places and spelling irregularities (BeautifulSoup).
- **Corpus analysis** with pandas: date normalisation, chronological density, proportion of uncertain letters (Unicode NFD), named entity recognition with UGARIT/grc-ner-bert evaluated with strict (F1 0.41) and lenient (F1 0.56) scores, and automatic extraction of 1,754 spelling changes with `difflib`, revealing phonetic shifts such as iotacism (ει → ι).
- **Streamlit web app**: filters, accent-insensitive Greek word search, clickable names, text annotated with editorial corrections, and a map of the places mentioned.

Run the app with `streamlit run streamlit_papyrus.py` after `pip install -r requirements.txt`.
