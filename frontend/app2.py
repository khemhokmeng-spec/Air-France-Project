import importlib.util
import io
import sys
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Veille financements", layout="wide")
st.title("Veille financements innovation")

AUJOURDHUI = pd.Timestamp.today().normalize()

# [AJOUT RUSSELL] Permet d'importer le dossier ai/ (moteur IA de Rakesh) depuis frontend/
RACINE_PROJET = Path(__file__).resolve().parent.parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

# [AJOUT RUSSELL] Sert à : savoir si le moteur IA de Rakesh peut tourner (paquet sentence-transformers installé).
# On vérifie seulement sa présence : le moteur, très lourd, n'est chargé qu'au clic sur
# "Analyser mon projet", pour que la page s'ouvre vite. Sinon : analyse par mots-clés de Manon.
IA_DISPONIBLE = importlib.util.find_spec("sentence_transformers") is not None


# [AJOUT RUSSELL] Vraies offres collectées chaque jour par le robot GitHub (data/funding_offers.csv)
FICHIER_OFFRES = RACINE_PROJET / "data" / "funding_offers.csv"
COLONNES_TEXTE = ["titre", "financeur", "type_aide", "resume", "eligibilite",
                  "pieces_requises", "mots_cles", "lien"]


# [AJOUT RUSSELL] Sert à : lire les vraies offres et remplacer les cases vides par du texte vide,
# sinon les fonctions de recherche plantent.
@st.cache_data(ttl=3600)
def charger_offres():
    """Renvoie le tableau des vraies offres, avec les cases vides remplacées par du texte vide."""
    df = pd.read_csv(FICHIER_OFFRES)
    for col in COLONNES_TEXTE:
        if col not in df:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str).str.strip()
    df.loc[df["financeur"] == "", "financeur"] = "Non précisé"
    df.loc[df["type_aide"] == "", "type_aide"] = "Non précisé"
    df["date_limite"] = pd.to_datetime(df["date_limite"], errors="coerce")
    df["date_ajout"] = pd.to_datetime(df["date_ajout"], errors="coerce")
    return df.reset_index(drop=True)


# [AJOUT RUSSELL] Pas de fausses offres : si le fichier manque, l'app s'arrête avec un message clair.
if not FICHIER_OFFRES.exists():
    st.error(f"Fichier des offres introuvable : {FICHIER_OFFRES}. "
             "Récupérez la dernière version du dépôt (git pull).")
    st.stop()

offres = charger_offres()


# ------------------------------------------------------------------
# Fonctions
# ------------------------------------------------------------------
# Sert à : afficher une date au format JJ/MM/AAAA, ou "non précisée" s'il n'y en a pas.
def fmt_date(d):
    return f"{d:%d/%m/%Y}" if pd.notna(d) else "non précisée"


# Sert à : mettre un texte en minuscules et sans accents,
# pour que "Décarbonation" et "decarbonation" soient trouvés pareil.
def normaliser(texte):
    """Met en minuscules et enlève les accents."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


# Sert à : créer le zip du bouton "Checklist des pièces" (récap de l'offre + pièces à fournir).
def dossier_candidature(offre):
    """Zip avec la checklist des pièces à fournir (pas de rédaction)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        recap = f"""{offre['titre']}
Financeur : {offre['financeur']}
Date limite : {fmt_date(offre['date_limite'])}
Lien : {offre['lien']}

Éligibilité :
{offre['eligibilite'] or 'Non précisée'}

Pièces à fournir :
{offre['pieces_requises'] or 'Non précisées : voir la page officielle'}
"""
        z.writestr("recapitulatif.txt", recap)
    buffer.seek(0)
    return buffer


# Sert à : extraire le texte du fichier projet déposé (PDF, PowerPoint, Word, Excel ou texte).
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


# Sert à : comparer le projet à chaque offre en comptant les mots-clés en commun,
# puis classer les offres de la plus proche à la moins proche.
def analyser_projet(texte, offres):
    """Compare le projet aux mots-clés de chaque offre.
    Version sans IA : plus tard, l'équipe IA remplacera cette fonction
    mais devra renvoyer les mêmes informations (voir le dictionnaire)."""
    texte = normaliser(texte)
    resultats = []
    for _, o in offres.iterrows():
        mots = [m.strip() for m in o["mots_cles"].split(",") if m.strip()]
        if not mots:  # [AJOUT RUSSELL] offre sans mots-clés : rien à comparer
            continue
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


# Sert à : afficher les résultats de l'analyse (niveau fort / moyen / faible, points communs).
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
            if r["lien"]:
                st.link_button("Voir l'offre officielle", r["lien"])


# [AJOUT RUSSELL] Sert à : lancer l'analyse IA de Rakesh (similarité de sens + score aviation)
# et renvoyer les meilleures offres avec leurs points forts et points faibles, en français.
def analyser_projet_ia(texte, offres, nombre):
    """Appelle le moteur IA (ai/summarizer.py). Les offres expirées sont retirées par le moteur."""
    from ai.summarizer import recommend_funding  # chargé seulement ici (lent la première fois)
    return recommend_funding(texte, offres, top_k=nombre, language="fr")


# [AJOUT RUSSELL] Sert à : afficher une carte par offre proposée par l'IA
# (score sur 100, points forts, points faibles, explication du score).
def afficher_resultats_ia(resultats):
    """Affiche les résultats du moteur IA."""
    for r in resultats:
        score = r["relevance_score"]
        if score >= 60:
            niveau = "🟢 Très pertinent"
        elif score >= 30:
            niveau = "🟠 Moyennement pertinent"
        else:
            niveau = "🔴 Peu pertinent"

        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 3, 2])
            c1.markdown(f"**{r['title']}** · {r['organization']}")
            c2.write(niveau)
            c3.write(f"Score : **{score:.0f}/100**")
            with st.expander("Points forts et points faibles"):
                st.markdown("**Points forts**")
                for p in r["strengths"] or ["Aucun point fort détecté"]:
                    st.write(f"- ✅ {p}")
                st.markdown("**Points faibles / à vérifier**")
                for p in r["weaknesses"] or ["Aucun"]:
                    st.write(f"- ⚠️ {p}")
                st.caption(r["explanation"])
            date = pd.to_datetime(r["deadline"], errors="coerce")
            st.caption(f"Date limite : {fmt_date(date)}")
            if r["official_link"].startswith("http"):
                st.link_button("Voir l'offre officielle", r["official_link"])


# [AJOUT RUSSELL] Sert à : garder seulement les offres qui contiennent un des mots tapés
# (dans le titre, le résumé ou les mots-clés). Utilisée par la veille ET par la recherche par thème.
def filtrer_par_mots(df, mots):
    """Garde les offres dont le titre, le résumé ou les mots-clés contiennent
    au moins un des mots (séparés par des virgules). Ignore accents et majuscules."""
    liste_mots = [normaliser(m.strip()) for m in mots.split(",") if m.strip()]
    if not liste_mots:
        return df
    texte_offre = (df["titre"] + " " + df["resume"] + " " +
                   df["mots_cles"]).apply(normaliser)
    return df[texte_offre.apply(lambda t: any(m in t for m in liste_mots))]


# [AJOUT RUSSELL] Sert à : transformer une date limite en texte coloré
# (🔴 si 7 jours ou moins, 🟢 sinon, ⚫ si clôturée, ⚪ si pas de date).
def texte_echeance(date_limite):
    """Texte coloré de la date limite (rouge à 7 jours ou moins)."""
    if pd.isna(date_limite):
        return "⚪ Pas de date limite"
    jours = (date_limite - AUJOURDHUI).days
    if jours < 0:
        return f"⚫ Clôturé le {fmt_date(date_limite)}"
    alerte = "🔴" if jours <= 7 else "🟢"
    return f"{alerte} Avant le {fmt_date(date_limite)} (J-{jours})"


# [AJOUT RUSSELL] Sert à : afficher la carte d'une offre (titre, financeur, échéance, "Voir plus", checklist).
# On l'utilise dans tous les onglets pour ne pas recopier le même code.
# `cle` = identifiant unique, sinon Streamlit plante quand deux boutons ont le même nom.
def afficher_offre(o, depuis, cle):
    """Carte d'une offre (utilisée par la veille et par la recherche).
    `cle` doit être unique sur la page (Streamlit l'exige pour les boutons)."""
    nouveau = o["date_ajout"] >= depuis
    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 2, 3])
        c1.markdown(f"{'🆕 ' if nouveau else ''}**{o['titre']}**")
        c2.write(f"{o['financeur']} · {o['type_aide']}")
        c3.write(texte_echeance(o["date_limite"]))
        with st.expander("Voir plus"):
            st.write(o["resume"] or "Pas de résumé.")
            st.markdown(f"**Éligibilité :** {o['eligibilite'] or 'non précisée'}")
            st.markdown(f"**Pièces requises :** {o['pieces_requises'] or 'non précisées (voir la page officielle)'}")
            st.caption(f"Ajoutée le {fmt_date(o['date_ajout'])}")
            if o["lien"]:
                st.link_button("Voir l'offre officielle", o["lien"])
        st.download_button("📋 Checklist des pièces", dossier_candidature(o),
                           file_name="checklist.zip", key=f"dl_{cle}")


# Colonnes exportées, dans l'ordre, avec un nom lisible dans Excel
# [AJOUT RUSSELL] Sert à : choisir les colonnes à exporter, leur ordre et leur nom dans Excel.
COLONNES_EXPORT = {
    "titre": "Titre", "financeur": "Financeur", "type_aide": "Type d'aide",
    "date_limite": "Date limite", "date_ajout": "Date d'ajout",
    "resume": "Résumé", "eligibilite": "Éligibilité",
    "pieces_requises": "Pièces requises", "mots_cles": "Mots-clés", "lien": "Lien",
}


# [AJOUT RUSSELL] Sert à : préparer le tableau avant l'export (bonnes colonnes, dates en JJ/MM/AAAA).
def preparer_export(df):
    """Tableau prêt à exporter : colonnes renommées, dates au format JJ/MM/AAAA."""
    export = df[list(COLONNES_EXPORT)].rename(columns=COLONNES_EXPORT)
    for col in ["Date limite", "Date d'ajout"]:
        export[col] = export[col].apply(fmt_date)
    return export


# [AJOUT RUSSELL] Sert à : créer le fichier CSV (avec ; et accents OK pour Excel en français).
def export_csv(df):
    # Point-virgule + BOM : s'ouvre correctement dans Excel en français
    return preparer_export(df).to_csv(index=False, sep=";").encode("utf-8-sig")


# [AJOUT RUSSELL] Sert à : créer le fichier Excel (.xlsx), avec des colonnes assez larges pour être lisibles.
def export_excel(df):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        preparer_export(df).to_excel(writer, index=False, sheet_name="Offres")
        feuille = writer.sheets["Offres"]
        for colonne in feuille.columns:  # largeur des colonnes lisible
            largeur = max(len(str(c.value or "")) for c in colonne)
            feuille.column_dimensions[colonne[0].column_letter].width = min(largeur + 2, 60)
    return buffer.getvalue()


# [AJOUT RUSSELL] Sert à : afficher les deux boutons "Export CSV" et "Export Excel" côte à côte.
# Les boutons sont grisés s'il n'y a aucune offre.
def boutons_export(df, nom, cle):
    """Deux boutons côte à côte : export CSV et export Excel."""
    c1, c2, _ = st.columns([1, 1, 3])
    c1.download_button("⬇️ Export CSV", export_csv(df), file_name=f"{nom}.csv",
                       mime="text/csv", key=f"csv_{cle}", disabled=df.empty)
    c2.download_button("⬇️ Export Excel", export_excel(df), file_name=f"{nom}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       key=f"xlsx_{cle}", disabled=df.empty)


derniere_maj = offres["date_ajout"].max()
st.caption(f"{len(offres)} offres · dernière mise à jour : {fmt_date(derniere_maj)}")


# [AJOUT RUSSELL] Nombre de cartes affichées d'un coup (afficher 1 000 cartes rendrait la page très lente)
PAR_PAGE = 30


# ------------------------------------------------------------------
# Onglets
# ------------------------------------------------------------------
tab1, tab_recherche, tab2 = st.tabs(["🔎 Veille des financements",
                                     "🧭 Recherche par thème / organisme",
                                     "📄 Analyse de mon projet"])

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

    liste = filtrer_par_mots(offres.copy(), mots)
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
    st.write(f"**{len(liste)} offre(s) trouvée(s)** · 🆕 {nb_nouvelles} nouvelle(s) "
             f"depuis le {depuis:%d/%m/%Y}")

    # [AJOUT RUSSELL] Export des offres affichées (donc avec les filtres appliqués)
    boutons_export(liste, f"offres_{AUJOURDHUI:%Y-%m-%d}", "veille")

    # [AJOUT RUSSELL] Affichage par pages de PAR_PAGE offres
    nb_pages = max(1, -(-len(liste) // PAR_PAGE))
    page = st.number_input(f"Page (sur {nb_pages})", min_value=1, max_value=nb_pages,
                           value=1, key="page_veille") if nb_pages > 1 else 1
    debut = (page - 1) * PAR_PAGE
    for i, o in liste.iloc[debut:debut + PAR_PAGE].iterrows():
        afficher_offre(o, depuis, f"veille_{i}")

# Onglet 2 : les deux modes de recherche  [AJOUT RUSSELL]
# Mode A : on tape un thème -> on voit les organismes qui le financent.
# Mode B : on choisit un organisme -> on voit toutes ses offres.
with tab_recherche:
    mode = st.radio("Je cherche…",
                    ["Par thème → quels organismes financent ce thème ?",
                     "Par organisme → quelles offres propose cet organisme ?"])
    ouvertes_seulement = st.checkbox("Seulement les offres encore ouvertes", value=True,
                                     key="recherche_ouvertes")
    base = offres
    if ouvertes_seulement:
        base = offres[offres["date_limite"].isna() | (offres["date_limite"] >= AUJOURDHUI)]

    if mode.startswith("Par thème"):
        # Mode A : thème -> organismes
        theme = st.text_input("Thème (plusieurs possibles, séparés par des virgules)",
                              placeholder="ex : décarbonation, innovation")
        if not theme.strip():
            st.info("Saisissez un thème pour voir les organismes qui le financent.")
        else:
            trouvees = filtrer_par_mots(base, theme)
            if trouvees.empty:
                st.warning("Aucun organisme ne finance ce thème dans les offres actuelles.")
            else:
                organismes = (trouvees.groupby("financeur")
                              .agg(nb=("titre", "size"),
                                   types=("type_aide", lambda s: ", ".join(sorted(s.unique()))),
                                   prochaine=("date_limite", "min"))
                              .sort_values(["nb", "prochaine"], ascending=[False, True]))
                st.write(f"**{len(organismes)} organisme(s)** financent ce thème "
                         f"({len(trouvees)} offre(s) au total)")
                # [AJOUT RUSSELL] Export en haut de la liste, comme dans les autres onglets
                boutons_export(trouvees, "offres_par_theme", "theme")
                for financeur, ligne in organismes.iterrows():
                    with st.container(border=True):
                        c1, c2, c3 = st.columns([4, 2, 3])
                        c1.markdown(f"🏢 **{financeur}**")
                        c2.write(f"{ligne['nb']} offre(s) · {ligne['types']}")
                        c3.write("Prochaine échéance : " + texte_echeance(ligne["prochaine"]))
                        with st.expander(f"Voir les offres de {financeur} sur ce thème"):
                            offres_org = trouvees[trouvees["financeur"] == financeur]
                            for i, o in offres_org.sort_values(
                                    "date_limite", na_position="last").head(PAR_PAGE).iterrows():
                                afficher_offre(o, depuis, f"theme_{i}")
    else:
        # Mode B : organisme -> offres
        choix = st.selectbox("Organisme", sorted(offres["financeur"].unique()),
                             index=None, placeholder="Choisissez un organisme")
        if choix is None:
            st.info("Choisissez un organisme pour voir toutes ses offres.")
        else:
            offres_org = (base[base["financeur"] == choix]
                          .sort_values("date_limite", na_position="last"))
            st.write(f"**{len(offres_org)} offre(s)** de {choix}")
            if offres_org.empty:
                st.warning("Cet organisme n'a pas d'offre ouverte en ce moment.")
            else:
                boutons_export(offres_org, f"offres_{normaliser(choix).replace(' ', '_')}",
                               "organisme")
                if len(offres_org) > PAR_PAGE:
                    st.caption(f"Affichage des {PAR_PAGE} premières : exportez pour voir la liste complète.")
                for i, o in offres_org.head(PAR_PAGE).iterrows():
                    afficher_offre(o, depuis, f"org_{i}")

# Onglet 3 : analyse de projet
# [AJOUT RUSSELL] Utilise le moteur IA de Rakesh ; sinon l'analyse par mots-clés de Manon.
with tab2:
    st.subheader("Déposez la présentation de votre projet")
    if IA_DISPONIBLE:
        st.info("Analyse par IA : le sens du projet est comparé à chaque offre "
                "(modèle multilingue), avec un bonus pour les offres liées à l'aviation. "
                "L'éligibilité reste à vérifier manuellement.")
    else:
        st.warning("Moteur IA non installé : analyse simple par mots-clés. "
                   "Pour activer l'IA : pip install sentence-transformers")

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
        elif IA_DISPONIBLE:
            with st.spinner("Analyse IA en cours (la première fois, le modèle se télécharge : "
                            "compter une à deux minutes)…"):
                resultats = analyser_projet_ia(texte, offres, PAR_PAGE)
            st.success(f"Analyse terminée : les {len(resultats)} offres les plus pertinentes, "
                       "de la meilleure à la moins bonne")
            afficher_resultats_ia(resultats)
        else:
            st.success("Analyse terminée : financements classés du plus proche au moins proche")
            ouvertes = offres[offres["date_limite"].isna() | (offres["date_limite"] >= AUJOURDHUI)]
            resultats = analyser_projet(texte, ouvertes)
            st.caption(f"Les {min(PAR_PAGE, len(resultats))} offres les plus proches "
                       f"sur {len(resultats)} offres ouvertes")
            afficher_resultats(resultats[:PAR_PAGE])