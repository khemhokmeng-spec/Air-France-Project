import io
import unicodedata
import zipfile

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Veille financements", layout="wide")
st.title("Veille financements innovation")

AUJOURDHUI = pd.Timestamp.today().normalize()


def jour(decalage):
    """Date relative à aujourd'hui : les données de test restent valides à chaque démo."""
    return AUJOURDHUI + pd.Timedelta(days=decalage)


# ------------------------------------------------------------------
# Données de test (plus tard : lues dans la base de données)
# ------------------------------------------------------------------
offres = pd.DataFrame([
    {"titre": "Aide pour l'innovation", "financeur": "Bpifrance",
     "type_aide": "Subvention", "date_limite": jour(11), "date_ajout": jour(-2),
     "resume": "Soutien aux projets d'innovation technologique.",
     "eligibilite": "PME et ETI françaises avec un projet innovant.",
     "pieces_requises": "Kbis, business plan, budget prévisionnel",
     "mots_cles": "innovation, technologie, R&D, prototype",
     "lien": "https://www.bpifrance.fr"},
    {"titre": "Décarbonation de l'industrie", "financeur": "ADEME",
     "type_aide": "Subvention", "date_limite": jour(31), "date_ajout": jour(-1),
     "resume": "Financement de projets de réduction des émissions.",
     "eligibilite": "Entreprises industrielles.",
     "pieces_requises": "Dossier technique, bilan carbone, devis",
     "mots_cles": "décarbonation, émissions, énergie, hydrogène, industrie",
     "lien": "https://www.ademe.fr"},
    {"titre": "Prêt innovation", "financeur": "Région Île-de-France",
     "type_aide": "Prêt", "date_limite": jour(4), "date_ajout": jour(-25),
     "resume": "Prêt pour accompagner le développement de nouveaux produits.",
     "eligibilite": "Entreprises implantées en Île-de-France.",
     "pieces_requises": "Kbis, bilans des 2 dernières années, plan de financement",
     "mots_cles": "île-de-france, développement, produit, croissance",
     "lien": "https://www.iledefrance.fr"},
    {"titre": "Appel à projets industrie verte", "financeur": "France 2030",
     "type_aide": "Subvention", "date_limite": jour(78), "date_ajout": jour(-40),
     "resume": "Soutien à l'industrialisation de technologies vertes.",
     "eligibilite": "Entreprises portant un projet d'industrialisation.",
     "pieces_requises": "Dossier de candidature, plan de financement, calendrier",
     "mots_cles": "industrie, industrialisation, technologie verte, énergie",
     "lien": "https://www.economie.gouv.fr/france-2030"},
])


offres["date_limite"] = pd.to_datetime(offres["date_limite"])
offres["date_ajout"] = pd.to_datetime(offres["date_ajout"])

derniere_maj = offres["date_ajout"].max()
st.caption(f"Dernière mise à jour des offres : {derniere_maj:%d/%m/%Y}")


# ------------------------------------------------------------------
# Fonctions
# ------------------------------------------------------------------
def fmt_date(d):
    return f"{d:%d/%m/%Y}" if pd.notna(d) else "non précisée"


def normaliser(texte):
    """Met en minuscules et enlève les accents."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def dossier_candidature(offre):
    """Zip avec la checklist des pièces à fournir (pas de rédaction)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        recap = f"""{offre['titre']}
Financeur : {offre['financeur']}
Date limite : {fmt_date(offre['date_limite'])}
Lien : {offre['lien']}

Éligibilité :
{offre['eligibilite']}

Pièces à fournir :
{offre['pieces_requises']}
"""
        z.writestr("recapitulatif.txt", recap)
    buffer.seek(0)
    return buffer


def lire_fichier(fichier):
    """Extrait le texte d'un PDF, PowerPoint, Word, Excel ou fichier texte."""
    nom = fichier.name.lower()
    if nom.endswith(".pdf"):
        from pypdf import PdfReader
        return " ".join((p.extract_text() or "") for p in PdfReader(fichier).pages)
    if nom.endswith(".pptx"):
        from pptx import Presentation
        textes = []
        for slide in Presentation(fichier).slides:
            for forme in slide.shapes:
                if forme.has_text_frame:
                    textes.append(forme.text_frame.text)
        return " ".join(textes)
    if nom.endswith(".docx"):
        from docx import Document
        return " ".join(p.text for p in Document(fichier).paragraphs)
    if nom.endswith(".xlsx"):
        from openpyxl import load_workbook
        classeur = load_workbook(fichier, data_only=True)
        valeurs = []
        for feuille in classeur.worksheets:
            for ligne in feuille.iter_rows(values_only=True):
                valeurs += [str(c) for c in ligne if c is not None]
        return " ".join(valeurs)
    return fichier.read().decode("utf-8", errors="ignore")


def analyser_projet(texte, offres):
    """Compare le projet aux mots-clés de chaque offre.
    Version sans IA : plus tard, l'équipe IA remplacera cette fonction
    mais devra renvoyer les mêmes informations (voir le dictionnaire)."""
    texte = normaliser(texte)
    resultats = []
    for _, o in offres.iterrows():
        mots = [m.strip() for m in o["mots_cles"].split(",") if m.strip()]
        trouves = [m for m in mots if normaliser(m)[:6] in texte]
        absents = [m for m in mots if m not in trouves]
        resultats.append({
            "titre": o["titre"],
            "financeur": o["financeur"],
            "total": len(mots),
            "trouves": trouves,
            "absents": absents,
            "part": len(trouves) / len(mots) if mots else 0,
            "date_limite": o["date_limite"],
            "lien": o["lien"],
        })
    return sorted(resultats, key=lambda r: (r["part"], len(r["trouves"])), reverse=True)


def afficher_resultats(resultats):
    """Affiche une carte par financement proposé."""
    for r in resultats:
        if r["part"] >= 0.6:
            niveau = "🟢 Rapprochement fort"
        elif r["part"] >= 0.3:
            niveau = "🟠 Rapprochement moyen"
        else:
            niveau = "🔴 Rapprochement faible"

        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 3, 2])
            c1.markdown(f"**{r['titre']}** · {r['financeur']}")
            c2.write(niveau)
            c3.write(f"{len(r['trouves'])} mots-clés sur {r['total']}")
            with st.expander("Points en commun et points à vérifier"):
                st.markdown("**Points en commun avec votre projet**")
                for m in r["trouves"] or ["Aucun"]:
                    st.write(f"- {m}")
                st.markdown("**À vérifier** (mots-clés de l'offre absents du projet)")
                for m in r["absents"] or ["Aucun"]:
                    st.write(f"- {m}")
            st.caption(f"Date limite : {fmt_date(r['date_limite'])}")
            st.link_button("Voir l'offre officielle", r["lien"])


# ------------------------------------------------------------------
# Onglets
# ------------------------------------------------------------------
tab1, tab2 = st.tabs(["🔎 Veille des financements", "📄 Analyse de mon projet"])

# Onglet 1 : veille des offres
with tab1:
    st.sidebar.header("Filtres")
    mots = st.sidebar.text_input("Mots-clés (séparés par des virgules)",
                                 placeholder="ex : hydrogène, décarbonation")
    financeurs = st.sidebar.multiselect("Financeur", offres["financeur"].unique())
    types = st.sidebar.multiselect("Type d'aide", offres["type_aide"].unique())
    depuis = pd.Timestamp(st.sidebar.date_input(
        "Nouveautés depuis le",
        value=(AUJOURDHUI - pd.Timedelta(days=14)).date()))
    seulement_nouveautes = st.sidebar.checkbox("Afficher seulement les nouveautés")
    masquer_expirees = st.sidebar.checkbox("Masquer les offres expirées", value=True)

    liste = offres.copy()
    if mots:
        liste_mots = [normaliser(m.strip()) for m in mots.split(",") if m.strip()]
        texte_offre = (liste["titre"] + " " + liste["resume"] + " " +
                       liste["mots_cles"]).apply(normaliser)
        liste = liste[texte_offre.apply(lambda t: any(m in t for m in liste_mots))]
    if financeurs:
        liste = liste[liste["financeur"].isin(financeurs)]
    if types:
        liste = liste[liste["type_aide"].isin(types)]
    if seulement_nouveautes:
        liste = liste[liste["date_ajout"] >= depuis]
    if masquer_expirees:
        liste = liste[liste["date_limite"].isna() | (liste["date_limite"] >= AUJOURDHUI)]

    liste = liste.sort_values("date_limite", na_position="last")

    nb_nouvelles = int((offres["date_ajout"] >= depuis).sum())
    st.write(f"**{len(liste)} offres affichées** · 🆕 {nb_nouvelles} nouvelle(s) "
             f"depuis le {depuis:%d/%m/%Y}")

    for i, o in liste.iterrows():
        nouveau = o["date_ajout"] >= depuis
        if pd.isna(o["date_limite"]):
            texte_date = "⚪ Pas de date limite"
        else:
            jours = (o["date_limite"] - AUJOURDHUI).days
            if jours < 0:
                texte_date = f"⚫ Clôturé le {fmt_date(o['date_limite'])}"
            else:
                alerte = "🔴" if jours <= 7 else "🟢"
                texte_date = f"{alerte} Avant le {fmt_date(o['date_limite'])} (J-{jours})"

        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 2, 3])
            c1.markdown(f"{'🆕 ' if nouveau else ''}**{o['titre']}**")
            c2.write(f"{o['financeur']} · {o['type_aide']}")
            c3.write(texte_date)
            with st.expander("Voir plus"):
                st.write(o["resume"])
                st.markdown(f"**Éligibilité :** {o['eligibilite']}")
                st.markdown(f"**Pièces requises :** {o['pieces_requises']}")
                st.caption(f"Ajoutée le {fmt_date(o['date_ajout'])}")
                st.link_button("Voir l'offre officielle", o["lien"])
            st.download_button("📋 Checklist des pièces", dossier_candidature(o),
                               file_name="checklist.zip", key=f"dl_{i}")

# Onglet 2 : analyse de projet
with tab2:
    st.subheader("Déposez la présentation de votre projet")
    st.info("Version de démonstration : le projet est comparé aux mots-clés de chaque "
            "offre. C'est un rapprochement de vocabulaire, pas une évaluation de "
            "l'éligibilité. Une analyse par IA (points forts et faibles) est prévue. "
            "Les offres affichées sont des exemples.")

    fichier = st.file_uploader("Fichier du projet (PDF, PowerPoint, Word, Excel)",
                               type=["pdf", "pptx", "docx", "xlsx", "txt"])

    if fichier is not None and st.button("Analyser mon projet"):
        try:
            texte = lire_fichier(fichier)
        except Exception as e:
            texte = ""
            st.error(f"Impossible de lire ce fichier : {e}")
        if not texte.strip():
            st.warning("Aucun texte trouvé dans ce fichier.")
        else:
            st.success("Analyse terminée : financements classés du plus proche au moins proche")
            afficher_resultats(analyser_projet(texte, offres))
