"""Interface Streamlit personnalisable pour l'extracteur de factures."""

import json
import hashlib
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from invoice_extractor import extract_fields, read_document
from llm_extractor import compare_extractions, extract_with_llm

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
    st.divider()
    st.markdown("### Extraction NLP / LLM")
    send_to_llm = st.checkbox("Autoriser l’envoi du texte à l’API OpenAI")
    api_key = ""
    model_name = "gpt-4o-mini"
    if send_to_llm:
        st.caption("Le texte extrait des factures sera transmis à OpenAI pour analyse. N’utilisez pas de documents confidentiels sans autorisation.")
        api_key = st.text_input("Clé API OpenAI", type="password", help="La clé est utilisée pour cette session et n’est pas enregistrée dans le projet.")
        model_name = st.text_input("Modèle", value="gpt-4o-mini")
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
    llm_cache = st.session_state.setdefault("llm_extractions", {})
    with st.spinner("Lecture et extraction en cours…"):
        for uploaded in uploads:
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=Path(uploaded.name).suffix.lower(), delete=False) as temp:
                    temp.write(uploaded.getvalue())
                    temp_path = Path(temp.name)
                source = read_document(temp_path)
                source_texts[uploaded.name] = source
                result = extract_fields(source, uploaded.name)
                result["extraction_llm"] = None
                result["comparaison"] = None
                result["erreur_llm"] = None
                if send_to_llm and api_key:
                    try:
                        cache_key = hashlib.sha256(f"{model_name}\0{source}".encode("utf-8")).hexdigest()
                        if cache_key not in llm_cache:
                            llm_cache[cache_key] = extract_with_llm(source, api_key, model_name)
                        llm_result = llm_cache[cache_key]
                        result["extraction_llm"] = llm_result
                        result["comparaison"] = compare_extractions(result, llm_result)
                    except Exception as llm_error:
                        result["erreur_llm"] = str(llm_error)
                results.append(result)
            except Exception as exc:
                results.append({"fichier": uploaded.name, "fournisseur": "", "numero_facture": "", "date": "", "total_ht": "", "tax": "", "total_ttc": "", "devise": "", "a_verifier": True, "alertes": [str(exc)], "extraction_llm": None, "comparaison": None, "erreur_llm": None})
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
        if selected.get("erreur_llm"):
            st.error(f"Erreur pendant l’extraction LLM : {selected['erreur_llm']}")
        if selected.get("comparaison"):
            st.markdown("#### Comparaison règles / LLM et contrôle des preuves")
            st.caption("Une preuve n’est validée que si l’extrait cité et la valeur figurent dans le texte source.")
            comparison_frame = pd.DataFrame.from_dict(selected["comparaison"], orient="index").reset_index(names="champ")
            st.dataframe(comparison_frame, use_container_width=True, hide_index=True)
        elif send_to_llm and not api_key:
            st.info("Saisissez votre clé API dans la barre latérale pour lancer l’analyse LLM.")
        if selected_name in source_texts:
            st.text_area("Texte extrait du document", source_texts[selected_name], height=260, key=f"source_{selected_name}")

    exported = edited.fillna("").to_dict(orient="records")
    for row, original in zip(exported, results):
        row["a_verifier"] = bool(original.get("a_verifier"))
        row["alertes"] = original.get("alertes", [])
        row["extraction_llm"] = original.get("extraction_llm")
        row["comparaison"] = original.get("comparaison")
        row["erreur_llm"] = original.get("erreur_llm")
    csv_rows = []
    for row in exported:
        csv_row = {key: value for key, value in row.items() if key not in {"extraction_llm", "comparaison"}}
        csv_row["alertes"] = "; ".join(row["alertes"])
        for field, details in (row.get("comparaison") or {}).items():
            csv_row[f"llm_{field}"] = details.get("llm")
            csv_row[f"validation_{field}"] = details.get("statut")
            csv_row[f"preuve_{field}"] = details.get("preuve")
        csv_rows.append(csv_row)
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
