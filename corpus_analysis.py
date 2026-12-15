# ANALYSE DU CORPUS DE PAPYRI

import ast
import difflib
import re
import unicodedata

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import seaborn as sns
from transformers import pipeline

### ANALYSE DU DATASET
df = pd.read_csv("papyrus_corpus.csv")
print(f"Le corpus contient {df.shape[0]} lignes et {df.shape[1]} colonnes.")
print(df.head(4)[["ID", "Language/script", "Content (beta!)", "Full Text"]])

# Avec la première partie, il est possible de voir que ce ne sont pas des papyrus documentaires grecs comme le reste 
# et il n'y a pas le texte entier, donc on les supprime ; pandas represente une case vide par NaN.

df = df.iloc[4:]   # on garde tout à partir de la 5e ligne
print(f"Après suppression des 4 premières lignes : {len(df)} papyrus")

nb_manquants = df["Full Text"].isna().sum() # sur pandas, .isna permet de compter les cases vides
print(f"{nb_manquants} textes n'ont pas été capturés (colonne 'Full Text' vide).")

df = df.dropna(subset=["Full Text"])   # supprime les lignes où Full Text est vide
print(f"Après nettoyage, la collection compte {len(df)} papyrus.")

# On trie la collection selon l'ID en ordre croissant :

# .astype(int) transforme le texte en nombre / .str.replace ("TM", "") enleve le prefix
df["num"] = df["ID"].str.replace("TM ", "").astype(int)
df = df.sort_values("num").reset_index(drop=True) #reset_index(drop=True) renumerote les lignes, vue que après le tri, ça a été melangé
print(df["ID"].head())

### ÉTUDE DE CORPUS : GENRE, LIEU ET DATE

# Quelles sont les différents genre de texte que l'on a collecté ? 

contenu = df["Content (beta!)"].fillna("Unknown") # les cases vides seront considerés "Unknown"
contenu = contenu.str.replace("See also.*", "", regex=True) # enlève "See also ..." et tout ce qui suit (.*)
df["Genre"] = contenu.str.extract(r"^([A-Za-z]+)")[0].str.capitalize() # début du texte + lettres + on s'arrete au 1er : ou espace + 1er mot, avec majuscule

genres = df["Genre"].value_counts()
print("Genres des textes :")
print(genres)

# pie chart

principaux = genres[genres >= 10]                
principaux["Autres"] = genres[genres < 10].sum()      

principaux.plot.pie(autopct="%1.0f%%", figsize=(7, 7))
plt.title("Genres des papyrus")
plt.ylabel("")
plt.show()

# combien de papyri ont-ils été réutilisés ?

nb_reutilises = df["Reuse type"].notna().sum() #.notna donne la TRUE quand la case n'est pas vide, c'est le contraire de isna.
print(f"{nb_reutilises} papyrus ont été réutilisés.")

# D'où viennent les papyri ?

### [(\-] veut dire « coupe sur ( ou sur - ». Le \ est nécessaire devant le -.
### .str[0] garde le premier morceau.
### .strip(" ?") enlève les espaces et les ? autour

df["Ville"] = df["Provenance"].str.split(r"[(\-]").str[0].str.strip(" ?")

villes = df["Ville"].value_counts()
print("Origine des papyrus :")
print(villes)

villes.plot.bar(figsize=(10, 6))
plt.title("Origine des papyrus")
plt.ylabel("Nombre de papyrus")
plt.show()

### CONCLUSION 
# En analysant le corpus, on peut conclure que la plupart des papyrus viennent d’Aphrodito et le reste d’Antinoopolis. Une petite porcentage vient d'autres villes.
# En ce que concerne le genre, la majorité s'agit de type contract, ensuite receipt et lettre. Il y a très peu des autres genres aussi.

### Identification de la date d'écriture
def trouver_date(texte):

    position = texte.find("AD ") # trouver le premier AD
    texte = texte[position:] # on coupe tout ce qui est avant lui
    nombres = re.findall(r"\d{3}", texte) # recuperer les nombres de 3 chiffres

    debut = int(nombres[0]) #on commence avec le 1er nombre
    fin = debut

    # si le 2e nombre est plus grand, c'est la fin de l'intervalle
    if len(nombres) >= 2:
        deuxieme = int(nombres[1])
        if debut < deuxieme < debut + 200:
            fin = deuxieme

    return (debut, fin)


df["debut"] = df["Date"].apply(lambda d: trouver_date(d)[0])
df["fin"] = df["Date"].apply(lambda d: trouver_date(d)[1])
print(df[["Date", "debut", "fin"]].head(10))


def formater(debut, fin):
    if debut == fin:
        return f"AD {debut}"
    else:
        return f"AD {debut} - {fin}"

dates_propres = []
for debut, fin in zip(df["debut"], df["fin"]):
    dates_propres.append(formater(debut, fin))
df["Date propre"] = dates_propres

print(df[["Date", "Date propre"]].head(10))

annees = []
for debut, fin in zip(df["debut"], df["fin"]):
    for annee in range(debut, fin + 1):
        annees.append(annee)

plt.figure(figsize=(10, 6))
sns.kdeplot(annees, fill=True) # fill=True colorie sous la courbe
plt.xlim(min(annees), max(annees)) # l'axe X commence et finit aux années extrêmes
plt.grid(True) # ajoute le quadrillage
plt.title("Density of papyrus per years")
plt.xlabel("Year")
plt.show()

### NETTOYAGE DU TEXTE GREC 
def nettoyer(texte):

    texte = re.sub(r"\|gap.*?\|", "", texte)
    texte = re.sub(r"\d+", "", texte)
    texte = texte.replace("†", "")
    texte = texte.replace("⳨", "")
    texte = re.sub(r"\s+", " ", texte)
    return texte.strip()

df["Texte nettoyé"] = df["Full Text"].apply(nettoyer)
print(df["Texte nettoyé"][0][:300])

def uncertain_portion(texte):
# on sépare les lettres et les signes afin d'identifier les petits points dessous de quelques lettres
    texte = unicodedata.normalize("NFD", texte)
    nb_lettres = 0
    nb_incertaines = 0
    dans_crochets = False

    for i in range(len(texte)):
        c = texte[i]
        if c == "[" or c == "(":
            dans_crochets = True # on entre dans une zone reconstituée
        elif c == "]" or c == ")":
            dans_crochets = False # on en sort ; il passe à True à chaque [ et revient à False en ]
        elif c.isalpha(): # si 'c' est une lettre
            nb_lettres = nb_lettres + 1
            point_dessous = (i + 1 < len(texte)) and (texte[i + 1] == "\u0323") # "\u0323" est le caractère Unicode pour les points dessous, on regarde ce qui vient après la lettre pour savoir si elle est pointée
            if dans_crochets or point_dessous:
                nb_incertaines = nb_incertaines + 1

    if nb_lettres == 0:
        return 0
    return nb_incertaines / nb_lettres

df["Uncertain Portion"] = df["Texte nettoyé"].apply(uncertain_portion)

nb = (df["Uncertain Portion"] > 1/3).sum()
print(f"{nb} papyrus ont plus d'un tiers de leur texte incertain.")

def enlever_crochets(texte):
    return re.sub(r"[\[\]()]", "", texte)  # on supprime [ ] ( ), mais garde ce qu'il y a dedans

df["Texte nettoyé"] = df["Texte nettoyé"].apply(enlever_crochets)
print(df["Texte nettoyé"][0][:200])

### IDENTIFICATION DE NOMS DES PERSONNES ET DE LIEUX
for i in range(5):
    print(df["People List"][i])

# À partir de ces résultats, il est possible de voir qu'il reste encore des déchets du scrapping ("subscribe to export to the table" et des chiffres collés aux mots), c'est d'où ce nettoyage.

def nettoyer_personnes(cellule):
    noms = []
    for nom in ast.literal_eval(cellule): # le texte devient une vraie liste
        if "Subscribe" in nom or "We currently" in nom:
            continue # on saute les déchets et passe directement au nom suivant
        nom = re.sub(r"[\d?]", "", nom).strip() # enlève chiffres et ?
        if nom.endswith("..."):
            continue  # on saute les noms coupés
        if nom and nom not in noms: # pas de nom vide, pas de doublon
            noms.append(nom)
    return noms

df["People"] = df["People List"].apply(nettoyer_personnes)
print(df["People"].head())

def nettoyer_lieux(cellule):
    lieux = []
    for expression in ast.literal_eval(cellule):
        expression = re.sub(r"[\[\]()]", "", expression)
        for mot in expression.split():
            if mot[0].isupper() and mot not in lieux:
                lieux.append(mot)
    return lieux

df["Places"] = df["Places List"].apply(nettoyer_lieux)

ner = pipeline("token-classification",
               model="UGARIT/grc-ner-bert",
               aggregation_strategy="simple")

print(ner.model.config.id2label)

## Nettoyage du texte pour le modèle (sans points dessous ni symboles)
def preparation_ner(texte):
    texte = unicodedata.normalize("NFD", texte)
    texte = texte.replace("\u0323", "") # enlève les points sous les lettres
    texte = unicodedata.normalize("NFC", texte)
    texte = re.sub(r"\|.*?\|", " ", texte)  # enlève |guide-dot|, |monogram|...
    texte = re.sub(r"[-.…_*]+", " ", texte) # enlève ---, ..., etc
    return re.sub(r"\s+", " ", texte).strip()

def trouver_entites(texte):
    entites = []
    mots = preparation_ner(texte).split()

    for debut in range(0, len(mots), 100):
        morceau = " ".join(mots[debut:debut + 100])
        fin_precedente = None
        for e in ner(morceau):
            mot = e["word"]
            if mot.startswith("##") and e["start"] == fin_precedente:
                entites[-1][0] += mot[2:]
            else:
                entites.append([mot.replace("##", ""), e["entity_group"]])
            fin_precedente = e["end"]

    personnes, lieux, autres = [], [], []
    for mot, categorie in entites:
        if "PER" in categorie:
            liste = personnes
        elif "LOC" in categorie:
            liste = lieux
        else:
            liste = autres
        if mot not in liste:
            liste.append(mot)
    return personnes, lieux, autres

resultats = df["Texte nettoyé"].apply(trouver_entites)
df["People Ugarit"] = resultats.str[0]
df["Places Ugarit"] = resultats.str[1]
df["Other Ugarit"] = resultats.str[2]

print(df[["People", "People Ugarit", "Places", "Places Ugarit"]].head(10))

# on garde les lettres en minuscules, sans accents ni points
def normaliser(mot):
    mot = unicodedata.normalize("NFD", mot)
    mot = "".join(c for c in mot if c.isalpha())
    return mot.lower()
    
 # on garde toutes les entités dans un ensemble de mot et catégorie
def ensemble(personnes, lieux, autres=[]):
    s = set()
    for categorie, liste in [("PER", personnes), ("LOC", lieux), ("OTHER", autres)]:
        for nom in liste:
            for mot in nom.split():
                mot = normaliser(mot)
                if mot and mot != "ro":
                    s.add((mot, categorie))
    return s

def calculer_f1(df, severe=True):
    vp = 0 # vrais positifs : entités trouvées et dans la référence
    nb_predits = 0 # nombre d'entités trouvées par le modèle
    nb_reference = 0 # nombre d'entités dans la référence

    for _, ligne in df.iterrows(): # on parcourt chaque papyrus
        reference = ensemble(ligne["People"], ligne["Places"])
        prediction = ensemble(ligne["People Ugarit"], ligne["Places Ugarit"], ligne["Other Ugarit"])

        if not severe: # mode tolérant
            reference = {nom for nom, cat in reference}
            prediction = {nom for nom, cat in prediction}

        vp += len(reference & prediction)
        nb_predits += len(prediction)
        nb_reference += len(reference)

    precision = vp / nb_predits
    rappel = vp / nb_reference
    f1 = 2 * precision * rappel / (precision + rappel)
    return precision, rappel, f1

# Calcul de F1
p, r, f = calculer_f1(df, severe=True)
print(f"F1 sévère   : précision {p:.2f}, rappel {r:.2f}, F1 {f:.2f}")
p, r, f = calculer_f1(df, severe=False)
print(f"F1 tolérant : précision {p:.2f}, rappel {r:.2f}, F1 {f:.2f}")

### ÉTUDE DES FAUTES DE GRAPHIE
sm = difflib.SequenceMatcher(None, "σεσημειωμαι", "σεμημειωμαι")
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    print(tag, "σεσημειωμαι"[i1:i2], "->", "σεμημειωμαι"[j1:j2])

def sans_diacritiques(texte):
    texte = unicodedata.normalize("NFD", texte)
    texte = "".join(c for c in texte if c.isalpha())
    return texte.lower()

lignes = []
for cellule in df["Text Irregularities"]:
    for item in ast.literal_eval(cellule):
        papyrus, correct = item.split(": read ", 1)
        papyrus = sans_diacritiques(papyrus)
        correct = sans_diacritiques(correct)
        sm = difflib.SequenceMatcher(None, correct, papyrus)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                lignes.append({"old": correct[i1:i2],
                               "new": papyrus[j1:j2]})

sound_change_df = pd.DataFrame(lignes)
print(f"{len(sound_change_df)} changements trouvés.")
print(sound_change_df.head())

print("Les 10 changements les plus fréquents :")
print(sound_change_df.value_counts().head(10))

compte = sound_change_df["old"].value_counts()
print("Graphèmes modifiés plus de 30 fois :")
print(compte[compte > 30])

# # Avec ce CSV, 13 graphèmes dépassent 30 modifications ; on garde les 8 plus fréquents
top8 = compte.head(8).index

fig, axes = plt.subplots(4, 2, figsize=(14, 18))

for ax, grapheme in zip(axes.flat, top8):
    nouveaux = sound_change_df[sound_change_df["old"] == grapheme]["new"].value_counts()
    ax.pie(nouveaux,
           labels=nouveaux.index,
           autopct="%1.1f%%",
           startangle=90)
    ax.set_title(f"Old Sound: {grapheme}")

plt.tight_layout()
plt.show()

# GRAPHE DE CHANGEMENTS DE GRAPHÈMES
G = nx.DiGraph()
paires = sound_change_df.value_counts()
for (old, new), nb in paires.items():
    if nb >= 10:
        G.add_edge(old if old else "∅", new if new else "∅", weight=nb)

plt.figure(figsize=(10, 8))
pos = nx.spring_layout(G, seed=1)
largeurs = [G[u][v]["weight"] / 20 for u, v in G.edges()]
nx.draw(G, pos, with_labels=True, node_color="lightblue", node_size=1200,
        font_size=14, width=largeurs, arrows=True)
plt.title("Graphe des changements de graphèmes")
plt.show()

## TRANSITION
print("Colonnes du DataFrame :")
print(df.columns.tolist())

print("\nNombre de cases vides par colonne :")
print(df.isna().sum()) #on compte les cases vides pour garder seulement ce qui est plus pertinent

colonnes_inutiles = ["Ro", "Authors / works", "Reuse note", "Book form", "Culture & genre", "Note", "Material","Language/script","People List", "Places List","Other Ugarit"]

df_propre = df.drop(columns=colonnes_inutiles)

print(f"Colonnes gardées ({len(df_propre.columns)}) :")
print(df_propre.columns.tolist())

df_propre.to_csv("clean_papyrus-corpus.csv", index=False)
print("Fichier clean_papyrus-corpus.csv enregistré.")
