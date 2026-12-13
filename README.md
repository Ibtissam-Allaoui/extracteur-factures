# Extracteur de données de factures

Projet Python de démonstration avec une interface web en français : extraction du fournisseur, de la référence, de la date, des totaux HT/TVA/TTC et de la devise depuis des PDF textuels ou des images. Les résultats peuvent être exportés en JSON ou CSV.

## Fonctionnalités

- Lecture PDF via `pdfplumber` et OCR d'images via Tesseract.
- Extraction locale de référence par motifs et règles lisibles.
- Mode LLM facultatif avec schéma JSON strict, comparaison entre règles et LLM, et vérification des preuves citées dans le texte source.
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

## Extraction LLM facultative

Le mode LLM est désactivé par défaut. Pour l'activer, cochez l'autorisation d'envoi dans la barre latérale, puis saisissez une clé API OpenAI et un modèle compatible avec les Structured Outputs (par défaut `gpt-4o-mini`). Le texte extrait de la facture sera envoyé à l'API OpenAI. Utilisez seulement des documents que vous êtes autorisé à transmettre. La clé n'est pas écrite dans les fichiers du projet.

La réponse suit un schéma JSON strict : chaque champ contient une valeur et un extrait justificatif. L'application vérifie que l'extrait et la valeur sont présents dans le texte source, puis compare la valeur du LLM avec celle des règles. Les désaccords et les preuves non retrouvées sont signalés pour revue humaine. Cette vérification textuelle ne garantit pas que le champ a été interprété correctement.

## Utilisation en ligne de commande

```bash
python invoice_extractor.py facture.pdf photo.jpg -o resultat.json
python invoice_extractor.py factures/*.pdf -o resultat.csv
```

Les champs inconnus sont laissés vides et expliqués dans `alertes`. Les montants sont conservés tels qu'ils apparaissent dans le document afin d'éviter une conversion numérique ambiguë (virgule ou point décimal).



<<<<<<< HEAD
=======
## Pistes d'amélioration pour le PFE

1. Ajouter un écran de revue pour corriger les champs et garder une trace des corrections.
2. Convertir les PDF scannés en images puis lancer l'OCR page par page.
3. Mesurer précision et rappel sur un petit corpus annoté, en séparant les factures utilisées pour le réglage.
4. Évaluer le mode LLM et la comparaison règles/LLM sur un corpus annoté, avec précision, rappel et taux de preuves vérifiées.
5. Documenter les cas d'erreur et protéger les données personnelles des factures.
>>>>>>> 8a75777 (Ajouter extraction LLM avec vérification des preuves)
