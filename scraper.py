import json, requests
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

# url: الصفحة اللي كنقراو منها
# motifs: الروابط ديال الأخبار فيها هاد الكلمات
# segments: شحال من جزء خاص يكون فالرابط (باش نحيدو روابط الأقسام)
SITES = [
    {"nom": "Université Mohammed Premier (Oujda)", "url": "https://www.ump.ma/fr/actualite",
     "motifs": ["/fr/actualite/"], "segments": 3},
    {"nom": "Université Abdelmalek Essaâdi (Tétouan)", "url": "https://www.uae.ac.ma/actualites",
     "motifs": ["/actualites/"], "segments": 3},
    {"nom": "Université Cadi Ayyad (Marrakech)", "url": "https://www.uca.ma/fr",
     "motifs": ["/fr/news/", "/fr/concours/"], "segments": 3},
    # موقع فيه RSS: لائحة ديال الأخبار مصاوبة للبرامج، ما محتاجش motif
    {"nom": "Université Ibn Tofail (Kénitra)", "rss": "https://www.uit.ac.ma/category/actualites/feed/"},
]

TYPES = {
    "مباراة": ["concours", "recrutement", "مباراة", "مباريات", "توظيف", "المترشحين", "الترشيح", "inscription", "التسجيل"],
    "امتحان": ["examen", "امتحان", "الامتحانات", "rattrapage", "exam"],
    "ندوة": ["séminaire", "colloque", "congrès", "conférence", "forum", "ندوة", "لقاء علمي", "مؤتمر"],
    "منحة": ["bourse", "erasmus", "منحة", "scholarship"],
}

def type_info(texte):
    t = texte.lower()
    for nom, mots in TYPES.items():
        if any(m in t for m in mots):
            return nom
    return "أخرى"

def lire_rss(site):
    r = requests.get(site["rss"], timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    racine = ET.fromstring(r.content)
    items = []
    for it in racine.iter("item"):
        titre = (it.findtext("title") or "").strip()
        lien = (it.findtext("link") or "").strip()
        if titre and lien:
            items.append({
                "universite": site["nom"],
                "titre": titre,
                "lien": lien,
                "type": type_info(titre + " " + lien),
            })
    return items[:30]

def lire_site(site):
    if "rss" in site:
        return lire_rss(site)
    r = requests.get(site["url"], timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    items, vus = [], set()
    for a in soup.find_all("a", href=True):
        lien = urljoin(site["url"], a["href"]).split("#")[0]
        chemin = urlparse(lien).path.strip("/")
        if not any(m in "/" + chemin + "/" for m in site["motifs"]):
            continue
        if len(chemin.split("/")) < site["segments"] or lien in vus:
            continue
        titre = (a.get("title") or a.get_text(" ", strip=True)).strip()
        if len(titre) < 10:  # روابط بحال "اقرأ المزيد"
            continue
        vus.add(lien)
        items.append({
            "universite": site["nom"],
            "titre": titre,
            "lien": lien,
            "type": type_info(titre + " " + lien),
        })
    return items[:30]

def main():
    try:
        with open("data.json", encoding="utf-8") as f:
            anciens = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        anciens = []
          for i in anciens:
        i["type"] = type_info(i["titre"] + " " + i["lien"])
    vus = {i["lien"] for i in anciens}
    nouveaux = []
    for site in SITES:
        try:
            trouves = lire_site(site)
            print(site["nom"], ":", len(trouves), "liens")
            for item in trouves:
                if item["lien"] not in vus:
                    nouveaux.append(item)
                    vus.add(item["lien"])
        except Exception as e:
            print("Erreur", site["nom"], e)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump((nouveaux + anciens)[:500], f, ensure_ascii=False, indent=1)
    print(len(nouveaux), "nouvelles infos")

main()
