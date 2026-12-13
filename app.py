"""Interface Streamlit personnalisable pour l'extracteur de factures."""

import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from invoice_extractor import extract_fields, read_document

st.set_page_config(page_title="Factura | Gestion intelligente", page_icon="🧾", layout="wide", initial_sidebar_state="expanded")

with st.sidebar:
    st.markdown("# 🧾 Factura")
    st.caption("GESTION DOCUMENTAIRE")
    st.divider()
    st.markdown("### Importer les documents")
    uploads = st.file_uploader("PDF ou image", type=["pdf", "png", "jpg", "jpeg", "tif", "tiff", "bmp"], accept_multiple_files=True, label_visibility="collapsed")
    st.divider()
    st.markdown("### Personnaliser l’interface")
    theme = st.selectbox("Thème", ["Clair", "Sombre"])
    accent_name = st.selectbox("Couleur d’accent", ["Bleu", "Violet", "Vert", "Corail"])
    accents = {"Bleu": "#4f6df5", "Violet": "#8b5cf6", "Vert": "#0f9f78", "Corail": "#e76f51"}
    st.caption("Traitement local : les factures restent sur cet ordinateur.")

dark = theme == "Sombre"
bg = "#111827" if dark else "#f4f7fb"
panel = "#1f2937" if dark else "#ffffff"
ink = "#f3f4f6" if dark else "#172033"
accent = accents[accent_name]
border = "#374151" if dark else "#e5eaf2"
st.markdown(f"""
<style>
  .stApp {{ background: {bg}; color: {ink}; }}
  [data-testid="stSidebar"] {{ background: {panel}; border-right: 1px solid {border}; }}
  [data-testid="stSidebar"] * {{ color: {ink}; }}
  .block-container {{ max-width: 1320px; padding-top: 2.1rem; padding-bottom: 3rem; }}
  .hero {{ background: linear-gradient(120deg, {accent}, #7c8cff); border-radius: 22px; padding: 28px 32px; color: white; margin-bottom: 24px; box-shadow: 0 12px 30px {accent}33; }}
  .hero h1 {{ color: white !important; font-size: 30px; margin: 0 0 8px 0; }}
  .hero p {{ color: #eef1ff; margin: 0; font-size: 15px; }}
  [data-testid="stMetric"] {{ background: {panel}; border: 1px solid {border}; padding: 18px 20px; border-radius: 16px; }}
  [data-testid="stDataEditor"] {{ border-radius: 14px; overflow: hidden; }}
  .stButton button, .stDownloadButton button {{ border-radius: 10px; }}
  div[data-testid="stFileUploader"] {{ background: {bg}; border: 1px dashed {accent}; border-radius: 14px; padding: 10px; }}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='hero'><h1>Vos factures, clairement organisées.</h1><p>Extraction intelligente · Vérification rapide · Export prêt à l’emploi</p></div>", unsafe_allow_html=True)

if not uploads:
    st.markdown("### Commencez par importer vos documents")
    st.write("Ajoutez une ou plusieurs factures depuis la barre latérale pour extraire leurs principales informations.")
    st.caption("Formats acceptés : PDF, PNG, JPG et TIFF. Les PDF scannés nécessitent encore un OCR séparé.")

if uploads:
    results = []
    source_texts = {}
    with st.spinner("Lecture et extraction en cours…"):
        for uploaded in uploads:
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=Path(uploaded.name).suffix.lower(), delete=False) as temp:
                    temp.write(uploaded.getvalue())
                    temp_path = Path(temp.name)
                source = read_document(temp_path)
                source_texts[uploaded.name] = source
                results.append(extract_fields(source, uploaded.name))
            except Exception as exc:
                results.append({"fichier": uploaded.name, "fournisseur": "", "numero_facture": "", "date": "", "total_ht": "", "tax": "", "total_ttc": "", "devise": "", "a_verifier": True, "alertes": [str(exc)]})
            finally:
                if temp_path:
                    temp_path.unlink(missing_ok=True)

    flagged = sum(bool(item.get("a_verifier")) for item in results)
    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Documents importés", len(results))
    metric2.metric("Extraction sans alerte", len(results) - flagged)
    metric3.metric("À contrôler", flagged)

    review_tab, details_tab, export_tab = st.tabs(["✍️  Vérification", "🔎  Détails", "📤  Export"])
    fields = ["fichier", "fournisseur", "numero_facture", "date", "total_ht", "tax", "total_ttc", "devise"]
    frame = pd.DataFrame(results).reindex(columns=fields).fillna("")
    with review_tab:
        st.subheader("Vérifier et corriger les champs")
        st.caption("Cliquez dans une cellule pour corriger une valeur. Ces corrections seront reprises dans les exports.")
        edited = st.data_editor(frame, use_container_width=True, hide_index=True, num_rows="fixed", key="invoice_results_editor", column_config={
            "fichier": st.column_config.TextColumn("Document", disabled=True),
            "fournisseur": st.column_config.TextColumn("Fournisseur"),
            "numero_facture": st.column_config.TextColumn("N° facture"),
            "date": st.column_config.TextColumn("Date"),
            "total_ht": st.column_config.TextColumn("Total HT"),
            "tax": st.column_config.TextColumn("TVA"),
            "total_ttc": st.column_config.TextColumn("Total TTC"),
            "devise": st.column_config.TextColumn("Devise"),
        })

    with details_tab:
        selected_name = st.selectbox("Choisir une facture", [item["fichier"] for item in results])
        selected = next(item for item in results if item["fichier"] == selected_name)
        for warning in selected.get("alertes", []):
            st.warning(warning)
        if not selected.get("alertes"):
            st.success("Aucune alerte détectée. Vérifiez tout de même les valeurs.")
        if selected_name in source_texts:
            st.text_area("Texte extrait du document", source_texts[selected_name], height=260, key=f"source_{selected_name}")

    exported = edited.fillna("").to_dict(orient="records")
    for row, original in zip(exported, results):
        row["a_verifier"] = bool(original.get("a_verifier"))
        row["alertes"] = original.get("alertes", [])
    csv_rows = [dict(row, alertes="; ".join(row["alertes"])) for row in exported]
    csv_content = pd.DataFrame(csv_rows).to_csv(index=False).encode("utf-8-sig")
    json_content = json.dumps(exported, ensure_ascii=False, indent=2).encode("utf-8")
    with export_tab:
        st.subheader("Télécharger les données")
        st.caption("Les corrections saisies dans l’onglet Vérification sont incluses.")
        csv_col, json_col = st.columns(2)
        csv_col.download_button("⬇  Télécharger en CSV", csv_content, "factures_extraites.csv", "text/csv", use_container_width=True)
        json_col.download_button("⬇  Télécharger en JSON", json_content, "factures_extraites.json", "application/json", use_container_width=True)

with st.expander("À propos et limites"):
    st.markdown("- Les PDF textuels sont lus directement ; les images utilisent Tesseract OCR.\n- Les PDF scannés ne sont pas convertis automatiquement en images.\n- Les règles peuvent manquer des informations selon la mise en page : vérifiez les valeurs avant usage.")
