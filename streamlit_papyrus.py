# Ce script doit être lancé avec 'streamlit run streamlit_papyrus.py'

import ast
import os
import re
import unicodedata
from annotated_text import annotated_text
import pandas as pd
import streamlit as st

# On garde seulement les lettres en minuscules
def normaliser(texte):
    texte = unicodedata.normalize("NFD", texte)
    texte = "".join(c for c in texte if c.isalpha() or c == " ")
    return texte.lower()

# On charge les données
@st.cache_data
def charger_donnees():
    df = pd.read_csv("clean_papyrus-corpus.csv")
    for col in ["People", "Places", "Text Irregularities"]:
        df[col] = df[col].apply(ast.literal_eval)
    df["Texte nettoyé"] = df["Texte nettoyé"].fillna("")
    df["Texte recherché"] = df["Texte nettoyé"].apply(normaliser)
    return df
df = charger_donnees()

# Page principale avec titre, image et description
st.title("La Chasse aux Papyrus")

if os.path.exists("papyrus.jpg"):
    st.image("papyrus.jpg")

st.markdown(f"""
Cette application permet d'explorer une collection de {len(df)} papyri grecs d'Égypte,
en grande partie de l'archive de Dioscore d'Aphrodito (VIᵉ siècle).

**Ce que vous pouvez faire :**
- filtrer la collection par provenance et par date
- choisir un papyrus pour afficher sa date, sa provenance, les personnes et les lieux mentionnés
- lire son texte grec

*Source des données : [Trismegistos](https://www.trismegistos.org/)*
""")

# Les filtres
st.sidebar.header("Filtres")

# provenance
villes = ["Toutes"] + sorted(df["Ville"].unique())
ville_choisie = st.sidebar.selectbox("Provenance", villes)

# date
annee_min = int(df["debut"].min())
annee_max = int(df["fin"].max())
debut_choisi, fin_choisie = st.sidebar.slider("Date (AD)", annee_min, annee_max, (annee_min, annee_max))
# j'ai ajouté une fonctionnalité pour que l'utilisateur puisse rechercher un mot directement, au cas où 
mot_cherche = st.sidebar.text_input("Rechercher un mot grec")

# on applique les filtres
filtre = df
if ville_choisie != "Toutes":
    filtre = filtre[filtre["Ville"] == ville_choisie]

filtre = filtre[(filtre["fin"] >= debut_choisi) & (filtre["debut"] <= fin_choisie)]
if mot_cherche:
    filtre = filtre[filtre["Texte recherché"].str.contains(normaliser(mot_cherche), regex=False)]

st.sidebar.write(f"{len(filtre)} papyri correspondent aux filtres.")

st.sidebar.header("Choisissez un papyrus")
papyrus_choisi = st.sidebar.selectbox(
    "Papyrus",
    filtre["ID"],
    index=None,
    placeholder="Sélectionnez un papyrus",
)
# BONUS : pour faire la carte, j'ai cherché les coordonnées des principales villes dans le site Trismegistos
COORDONNEES = {
    "αφροδιτ": ("Aphrodito", 26.833, 31.417),  
    "αφροτιτ": ("Aphrodito", 26.833, 31.417),            
    "ανταιο": ("Antaiopolis", 26.899, 31.517),        
    "αντινο": ("Antinoopolis", 27.811, 30.881),
    "ερμου": ("Hermopolis", 27.776, 30.805),
    "λυκων": ("Lykopolis", 27.181, 31.183),
    "πανο": ("Panopolis", 26.566, 31.746),
    "ζμιν": ("Panopolis", 26.566, 31.746),           
    "θηβαι": ("Thèbes / Thébaïde", 25.685, 32.636),
    "αλεξανδρ": ("Alexandrie", 31.198, 29.908),
}
def lieu_moderne(nom_grec):
    nom = normaliser(nom_grec)
    for racine, infos in COORDONNEES.items():
        if nom.startswith(racine):
            return infos
    return None

with st.expander("Regardez ici la carte des principales villes mentionnées dans les papyri !"):
    compte = {}
    for liste in filtre["Places"]:
        lieux_du_papyrus = set()
        for nom in liste:
            infos = lieu_moderne(nom)
            if infos is not None:
                lieux_du_papyrus.add(infos)
        for infos in lieux_du_papyrus:
            compte[infos] = compte.get(infos, 0) + 1

    if compte:
        lignes = []
        for (lieu, lat, lon), nb in compte.items():
            lignes.append({"lieu": lieu, "lat": lat, "lon": lon, "nb papyri": nb})
        carte = pd.DataFrame(lignes)
        carte["taille"] = carte["nb papyri"] * 50 + 2000
        st.map(carte, latitude="lat", longitude="lon", size="taille")
        st.dataframe(carte[["lieu", "nb papyri"]].sort_values("nb papyri", ascending=False),
                     hide_index=True)
        st.caption("Coordonnées relevées sur Trismegistos (TM Geo).")
    else:
        st.write("Aucun lieu connu pour les papyri filtrés.")

# Affichage du papyrus
def afficher_ligne(cle, valeur):
    col1, col2 = st.columns([1, 3])
    col1.markdown(f"**{cle}**")
    if isinstance(valeur, list):
        valeur = ", ".join(valeur) if valeur else "—"
    col2.write(valeur)

def afficher_noms_cliquables(cle,noms,colonne):
    col1, col2 = st.columns([1,3])
    col1.markdown(f"{cle}")
    if not noms:
        col2.write("-")
        return
    boutons = col2.columns(4)
    for i, nom in enumerate(noms):
        if boutons[i % 4].button(nom, key=f"{colonne}_{nom}"):
            st.session_state["nom_clique"] = nom
            st.session_state["colonne_cliquee"] = colonne

def afficher_texte_annote(texte, irregularites):
    corrections = {}
    for item in irregularites:
        if ": read " in item:
            forme_papyrus, forme_correcte = item.split(": read ", 1)
            if normaliser(forme_papyrus).strip() != "":
               corrections[normaliser(forme_papyrus)] = forme_correcte

    morceaux = []
    for mot in texte.split():
        if normaliser(mot) != "" and normaliser(mot) in corrections:
           morceaux.append((mot.replace("*", ""), "-> " + corrections[normaliser(mot)]))
        else:
            morceaux.append(mot)
        morceaux.append(" ")
    annotated_text(*morceaux)

if papyrus_choisi is not None:
    papyrus = df[df["ID"] == papyrus_choisi].iloc[0]

    st.divider()
    st.markdown(
        f"<h2 style='text-align: center'>{papyrus['ID']}</h2>",
        unsafe_allow_html=True,
    )

    afficher_ligne("Date", papyrus["Date propre"])
    afficher_ligne("Provenance", papyrus["Provenance"])
    afficher_noms_cliquables("Personnes", papyrus["People"], "People")
    afficher_noms_cliquables("Lieux", papyrus["Places"], "Places")
    afficher_ligne("Text Irregularities", papyrus["Text Irregularities"])

    if "nom_clique" in st.session_state:
         nom = st.session_state["nom_clique"]
         colonne = st.session_state["colonne_cliquee"]
         resultats = df[df[colonne].apply(lambda liste: nom in liste)]
         st.subheader(f"Papyri où {nom} apparaît ({len(resultats)})")
         st.dataframe(resultats[["ID", "Date", "Genre", "Ville"]], hide_index=True)

    st.subheader("Texte")
    onglet1, onglet2 = st.tabs(["Texte édité", "Texte annoté"])
    with onglet1:
        texte = papyrus["Full Text"]
        texte = re.sub(r"\|gap=(\d+)_lines\|", r"[\1 lignes perdues]", texte)
        texte = re.sub(r"\|gap=\d+\|", "[lacune]", texte)
        texte = re.sub(r"\|[a-z-]+\|", "", texte)
        texte = re.sub(r" (\d+) ", r"  \n**\1** ", " " + texte)
        st.markdown(texte)

    with onglet2:
        afficher_texte_annote(papyrus["Texte nettoyé"], papyrus["Text Irregularities"])
else:
    st.info("Choisissez un papyrus pour afficher ses informations :)")