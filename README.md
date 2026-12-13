# Extracteur de données de factures

Projet Python de démonstration avec une interface web en français : extraction du fournisseur, de la référence, de la date, des totaux HT/TVA/TTC et de la devise depuis des PDF textuels ou des images. Les résultats peuvent être exportés en JSON ou CSV.

## Fonctionnalités

- Lecture PDF via `pdfplumber` et OCR d'images via Tesseract.
- Extraction de champs par motifs et règles lisibles, sans envoyer les factures à un service externe.
- Alertes lorsque des champs manquent et indicateur `a_verifier` pour une validation humaine.
- Traitement par lot de plusieurs factures.
- Interface graphique avec dépôt de fichiers, tableau de résultats et boutons d'export.

## Installation

Python 3.10 ou plus récent est conseillé.

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
```

Pour l'OCR des images, installez aussi le programme Tesseract sur votre ordinateur et assurez-vous que sa commande est accessible dans le terminal. Les langues française et anglaise doivent être disponibles (`fra` et `eng`). Les PDF contenant du texte sont lus directement. Les PDF scannés nécessitent une étape de conversion en images avant l'OCR dans cette première version.

## Lancer l'application

Dans PowerShell, depuis le dossier du projet :

```powershell
py -m pip install --retries 10 --timeout 100 -r requirements.txt
py -m streamlit run app.py
```

Streamlit ouvre l'application dans le navigateur. Déposez une ou plusieurs factures, vérifiez les champs puis téléchargez le CSV ou JSON.

## Utilisation en ligne de commande

```bash
python invoice_extractor.py facture.pdf photo.jpg -o resultat.json
python invoice_extractor.py factures/*.pdf -o resultat.csv
```

Les champs inconnus sont laissés vides et expliqués dans `alertes`. Les montants sont conservés tels qu'ils apparaissent dans le document afin d'éviter une conversion numérique ambiguë (virgule ou point décimal).

## Limites connues

- Les formats de factures varient beaucoup : les expressions régulières sont une base de démonstration, pas une garantie de reconnaissance.
- Le fournisseur peut être estimé à partir des premières lignes si aucun libellé explicite n'est trouvé.
- Les factures en tableau complexe, manuscrites, floues ou scannées en PDF demandent des améliorations OCR et une validation humaine.
- Ne présentez pas les champs extraits comme exacts sans les comparer à la facture source.

## Pistes d'amélioration pour le PFE

1. Ajouter un écran de revue pour corriger les champs et garder une trace des corrections.
2. Convertir les PDF scannés en images puis lancer l'OCR page par page.
3. Mesurer précision et rappel sur un petit corpus annoté, en séparant les factures utilisées pour le réglage.
4. Ajouter une extraction assistée par modèle NLP/LLM avec schéma JSON strict, puis comparer ses résultats aux règles et contrôler chaque valeur avec le texte source.
5. Documenter les cas d'erreur et protéger les données personnelles des factures.
