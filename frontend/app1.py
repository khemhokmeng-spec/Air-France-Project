import io
import zipfile

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Veille financements", layout="wide")
st.title("Veille financements innovation")

# ---------------------------------------------------------------
# DONNÉES DE TEST (plus tard : elles viendront de la base SQLite)
# ---------------------------------------------------------------
offres = pd.DataFrame([
    {"titre": "Aide pour l'innovation", "financeur": "Bpifrance",
     "type_aide": "Subvention", "date_limite": "2026-11-20",
     "resume": "Soutien aux projets d'innovation technologique.",
     "eligibilite": "PME et ETI françaises avec un projet innovant.",
     "pieces_requises": "Kbis, business plan, budget prévisionnel",
     "mots_cles": "innovation, technologie, R&D, prototype",
     "lien": "https://www.bpifrance.fr"},

    {"titre": "Décarbonation de l'industrie", "financeur": "ADEME",
     "type_aide": "Subvention", "date_limite": "2026-12-15",
     "resume": "Financement de projets de réduction des émissions.",
     "eligibilite": "Entreprises industrielles.",
     "pieces_requises": "Dossier technique, bilan carbone, devis",
     "mots_cles": "décarbonation, émissions, énergie, hydrogène, industrie",
     "lien": "https://www.ademe.fr"},

    {"titre": "Prêt innovation", "financeur": "Région Île-de-France",
     "type_aide": "Prêt", "date_limite": "2026-11-08",
     "resume": "Prêt pour accompagner le développement de nouveaux produits.",
     "eligibilite": "Entreprises implantées en Île-de-France.",
     "pieces_requises": "Kbis, bilans des 2 dernières années, plan de financement",
     "mots_cles": "île-de-france, développement, produit, croissance",
     "lien": "https://www.iledefrance.fr"},
])
offres["date_limite"] = pd.to_datetime(offres["date_limite"])


# ---------------------------------------------------------------
# FONCTIONS
# ---------------------------------------------------------------
def dossier_candidature(offre):
    """Crée un zip avec un récapitulatif de l'offre."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        recap = f"""{offre['titre']}
Financeur : {offre['financeur']}
Date limite : {offre['date_limite']:%d/%m/%Y}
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
    """Extrait le texte d'un PDF ou d'un fichier texte déposé."""
    if fichier.name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        lecteur = PdfReader(fichier)
        return " ".join((page.extract_text() or "") for page in lecteur.pages)
    return fichier.read().decode("utf-8", errors="ignore")


def analyser_projet(texte, offres):
    """VERSION SIMULÉE : compte les mots-clés de chaque offre présents
    dans le texte du projet. À remplacer plus tard par un modèle de langage IA. """
    texte = texte.lower()
    resultats = []
    for _, o in offres.iterrows():
        mots = [m.strip() for m in o["mots_cles"].split(",")]
        trouves = [m for m in mots if m in texte]
        score = round(10 * len(trouves) / len(mots), 1)
        if score >= 6:
            chances = "Élevées"
        elif score >= 3:
            chances = "Moyennes"
        else:
            chances = "Faibles"
        resultats.append({
            "Financement": o["titre"],
            "Financeur": o["financeur"],
            "Score /10": score,
            "Chances": chances,
            "Points communs trouvés": ", ".join(trouves) if trouves else "aucun",
            "Date limite": o["date_limite"].strftime("%d/%m/%Y"),
        })
    return pd.DataFrame(resultats).sort_values("Score /10", ascending=False)


# ---------------------------------------------------------------
# ONGLETS
# ---------------------------------------------------------------
tab1, tab2 = st.tabs(["🔎 Veille des financements", "📄 Analyse de mon projet"])

# ----- ONGLET 1 : la liste d'offres (ton code d'avant) -----
with tab1:
    st.sidebar.header("Filtres")
    mots = st.sidebar.text_input("Mots-clés")
    financeurs = st.sidebar.multiselect("Financeur", offres["financeur"].unique())

    liste = offres.copy()
    if mots:
        liste = liste[liste["titre"].str.contains(mots, case=False) |
                      liste["resume"].str.contains(mots, case=False)]
    if financeurs:
        liste = liste[liste["financeur"].isin(financeurs)]

    liste = liste.sort_values("date_limite")
    st.write(f"**{len(liste)} offres**")

    for i, o in liste.iterrows():
        jours = (o["date_limite"] - pd.Timestamp.today()).days
        alerte = "🔴" if jours <= 7 else "🟢"
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 2, 2])
            c1.markdown(f"**{o['titre']}**")
            c2.write(f"{o['financeur']} · {o['type_aide']}")
            c3.write(f"{alerte} {o['date_limite']:%d/%m/%Y}")
            with st.expander("Voir plus"):
                st.write(o["resume"])
                st.markdown(f"**Éligibilité :** {o['eligibilite']}")
                st.markdown(f"**Pièces requises :** {o['pieces_requises']}")
                st.link_button("Voir l'offre officielle", o["lien"])
            st.download_button("📁 Préparer le dossier", dossier_candidature(o),
                               file_name="dossier.zip", key=f"dl_{i}")

# ----- ONGLET 2 : l'analyse de projet (nouveau) -----
with tab2:
    st.subheader("Déposez la présentation de votre projet")
    st.info("⚠️ Version de démonstration : l'analyse est simulée "
            "(comparaison de mots-clés). Elle sera remplacée par une IA.")

    fichier = st.file_uploader("Fichier du projet (PDF ou TXT)", type=["pdf", "txt"])

    if fichier is not None and st.button("Analyser mon projet"):
        texte = lire_fichier(fichier)
        if not texte.strip():
            st.warning("Impossible de lire du texte dans ce fichier.")
        else:
            classement = analyser_projet(texte, offres)
            st.success("Analyse terminée")
            st.dataframe(classement, hide_index=True, use_container_width=True)