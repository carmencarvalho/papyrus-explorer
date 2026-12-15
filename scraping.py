import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (projet etudiant TAL)"}

def texte_du_bloc(soup, id_bloc):
    bloc = soup.find(id=id_bloc)
    if bloc is None:
        return None
    titre = bloc.find(["h3", "h4"])
    if titre is not None:
        titre.extract()
    texte = bloc.get_text(" ", strip=True)
    texte = texte.replace("Please subscribe to follow this link", "")
    return texte.lstrip("→ ").strip()


def liste_du_bloc(soup, id_bloc):
    bloc = soup.find(id=id_bloc)
    if bloc is None:
        return []
    resultat = []
    for li in bloc.find_all("li"):
        texte = li.get_text(" ", strip=True)
        texte = re.sub(r"^\d+\s*", "", texte)
        if texte and "Subscribe" not in texte and "We currently do not have" not in texte:
            resultat.append(texte)
    return list(dict.fromkeys(resultat))


def lieux_du_bloc(soup):
    bloc = soup.find(id="places-list")
    lieux = {}
    if bloc is None:
        return lieux
    for li in bloc.find_all("li"):
        nom = li.get_text(" ", strip=True)
        lien = li.find("a", href=True)
        numero = lien["href"].rstrip("/").split("/")[-1] if lien else None
        if nom:
            lieux[nom] = numero
    return lieux


def texte_principal(soup):
    if "We currently do not have a full-text version" in soup.get_text():
        return None
    bloc = soup.find(id="words-full-text")
    if bloc is None:
        return None
    for annotation in bloc.find_all("span", class_="tooltiptext"):
        annotation.extract()
    reference = bloc.find("p", class_="semibold")
    if reference is not None:
        reference.extract()
    texte = bloc.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", texte)


def scrap_html(html):
    soup = BeautifulSoup(html, "html.parser")
    infos = {}

    bloc = soup.find(id="text-details")
    if bloc is not None:
        for division in bloc.find_all(class_="division"):
            span = division.find("span", class_="semibold")
            if span is None:
                continue
            nom = span.get_text(strip=True).rstrip(":")
            span.extract()
            infos[nom] = division.get_text(" ", strip=True)

    infos["Publications"] = texte_du_bloc(soup, "text-publs")
    infos["Collections"] = texte_du_bloc(soup, "text-coll")
    infos["Archive"] = texte_du_bloc(soup, "text-arch")
    infos["Full Text"] = texte_principal(soup)
    infos["People List"] = liste_du_bloc(soup, "people-list")
    infos["Places List"] = lieux_du_bloc(soup)
    infos["Text Irregularities"] = liste_du_bloc(soup, "texirr-list")
    return infos


def scrap_papyrus(url):
    page = requests.get(url, headers=HEADERS)
    if page.status_code != 200:
        print(f"Erreur {page.status_code} pour {url}")
        return None
    return scrap_html(page.text)


def main():
    # lire la liste des papyri et construire les URL
    meta = pd.read_csv("papyrus_metadata.csv")
    ids = meta["ID"].tolist()
    ids = ids

    # pour scraper chaque page
    resultats = []
    for numero, id_papyrus in enumerate(ids, start=1):
        url = "https://www.trismegistos.org/text/" + id_papyrus.replace("TM ", "")
        print(f"{numero}/{len(ids)} : {url}")
        infos = scrap_papyrus(url)
        if infos is not None:
            infos["ID"] = id_papyrus
            resultats.append(infos)
        time.sleep(1)

    # Tout est sauvegardé dans un CSV
    df = pd.DataFrame(resultats)
    df.to_csv("papyri.csv", index=False)
    print(f"{len(df)} papyri enregistrés dans papyri.csv")


if __name__ == "__main__":
    main()