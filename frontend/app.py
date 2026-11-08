import streamlit as st
import pandas as pd

st.set_page_config(page_title="Veille financements", layout="wide")
st.title("Veille financements innovation")

# Fausses données pour tester l'affichage
offres = pd.DataFrame([
    {"titre": "Aide pour l'innovation", "financeur": "Bpifrance",
     "type_aide": "Subvention", "date_limite": "2026-11-20",
     "resume": "Soutien aux projets d'innovation technologique.",
     "lien": "https://www.bpifrance.fr"},

    {"titre": "Décarbonation de l'industrie", "financeur": "ADEME",
     "type_aide": "Subvention", "date_limite": "2026-12-15",
     "resume": "Financement de projets de réduction des émissions.",
     "lien": "https://www.ademe.fr"},

     
    {"titre": "Prêt innovation", "financeur": "Région Île-de-France",
     "type_aide": "Prêt", "date_limite": "2026-11-08",
     "resume": "Prêt pour accompagner le développement de nouveaux produits.",
     "lien": "https://www.iledefrance.fr"},
])
offres["date_limite"] = pd.to_datetime(offres["date_limite"])

# Filtres
st.sidebar.header("Filtres")
mots = st.sidebar.text_input("Mots-clés")
financeurs = st.sidebar.multiselect("Financeur", offres["financeur"].unique())

if mots:
    offres = offres[offres["titre"].str.contains(mots, case=False) |
                    offres["resume"].str.contains(mots, case=False)]
if financeurs:
    offres = offres[offres["financeur"].isin(financeurs)]

offres = offres.sort_values("date_limite")
st.write(f"**{len(offres)} offres**")

# Cartes
for _, o in offres.iterrows():
    jours = (o["date_limite"] - pd.Timestamp.today()).days
    alerte = "🔴" if jours <= 7 else "🟢"
    with st.container(border=True):
        c1, c2, c3 = st.columns([4, 2, 2])
        c1.markdown(f"**{o['titre']}**")
        c2.write(f"{o['financeur']} · {o['type_aide']}")
        c3.write(f"{alerte} {o['date_limite']:%d/%m/%Y}")
        with st.expander("Voir plus"):
            st.write(o["resume"])
            st.link_button("Voir l'offre officielle", o["lien"])
            