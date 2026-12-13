# Extracteur intelligent de factures

Application Python avec interface web Streamlit pour extraire des informations de factures, les vérifier et les exporter. Le projet compare une extraction par règles à une extraction facultative par LLM.

## Fonctionnalités

- Import de plusieurs factures PDF textuelles ou d’images (PNG, JPG, TIFF).
- Extraction des champs fournisseur, numéro, date, total HT, TVA, total TTC et devise.
- Mode LLM optionnel avec réponse contrainte par un schéma JSON strict.
- Comparaison entre les règles et le LLM, avec extrait justificatif pour chaque champ.
- Contrôle automatique indiquant si la valeur et sa preuve apparaissent dans le texte extrait.
- Tableau modifiable, alertes de vérification et aperçu du texte source.
- Export des données corrigées en CSV ou JSON.
- Interface personnalisable : thème clair ou sombre et couleur d’accent.

## Technologies

Python, Streamlit, pandas, pdfplumber, Tesseract OCR et API OpenAI (facultative).

## Installation sur Windows

Ouvrez PowerShell dans le dossier du projet et installez les dépendances :

```powershell
py -m pip install --retries 10 --timeout 100 -r requirements.txt
```

Pour reconnaître le texte des images, installez également [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) et assurez-vous que les langues française et anglaise (`fra` et `eng`) sont disponibles. Les PDF scannés ne sont pas encore convertis automatiquement en images.

## Lancer l’application

```powershell
py -m streamlit run app.py
```

Streamlit ouvre l’application dans le navigateur. Importez vos factures depuis la barre latérale, corrigez les champs dans l’onglet **Vérification**, consultez les preuves dans **Détails**, puis exportez les résultats.

## Activer l’extraction LLM

Le mode LLM est désactivé par défaut. Pour l’utiliser :

1. Cochez **Autoriser l’envoi du texte à l’API OpenAI** dans la barre latérale.
2. Saisissez une clé API OpenAI et choisissez un modèle compatible avec les Structured Outputs (le modèle proposé par défaut est `gpt-4o-mini`).
3. Importez la facture. Dans **Détails**, comparez les valeurs obtenues par règles et par LLM, ainsi que les extraits justificatifs.

Le texte extrait est envoyé à l’API OpenAI lorsque cette option est activée. N’envoyez que des documents que vous êtes autorisé à transmettre. L’utilisation de l’API peut entraîner des frais selon le compte. La clé est saisie dans l’interface et ne doit jamais être enregistrée dans Git ou publiée sur GitHub.

Le schéma JSON strict garantit la forme de la réponse, mais pas l’exactitude de l’extraction. Le contrôle des preuves vérifie la présence de l’extrait et de la valeur dans le texte lu ; il ne remplace pas la vérification de la facture originale.

## Lancer en ligne de commande

L’extraction par règles reste disponible sans LLM :

```powershell
py invoice_extractor.py "C:\chemin\vers\facture.pdf" -o resultat.json
py invoice_extractor.py "C:\chemin\vers\facture.pdf" -o resultat.csv
```

## Structure du projet

```text
app.py                 Interface Streamlit
invoice_extractor.py   Extraction par règles et lecture PDF/OCR
llm_extractor.py       Extraction LLM, schéma JSON et contrôle des preuves
requirements.txt       Dépendances Python
```

## Limites

- Les résultats par règles dépendent de la mise en page de la facture.
- Les PDF scannés ne sont pas encore traités directement ; utilisez un PDF avec texte ou une image.
- La qualité OCR dépend de la netteté de l’image et des langues installées.
- Vérifiez toujours les données extraites avec la facture d’origine avant de les utiliser.
