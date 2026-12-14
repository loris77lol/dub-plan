name: Synchronisation Automatique Pronote -> DUB/PLAN

on:
  schedule:
    # Exécution automatique toutes les heures (de 6h à 21h UTC, lundi à vendredi)
    - cron: '0 6-21 * * 1-5'
  workflow_dispatch: # Permet aussi de lancer la synchro manuellement en 1 clic

permissions:
  contents: write

jobs:
  sync-pronote:
    runs-on: ubuntu-latest
    steps:
      - name: Récupération du dépôt
        uses: actions/checkout@v4

      - name: Installation de Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Installation de pronotepy
        run: pip install pronotepy

      - name: Extraction de l'emploi du temps Pronote
        env:
          PRONOTE_URL: ${{ secrets.PRONOTE_URL }}
          PRONOTE_USER: ${{ secrets.PRONOTE_USER }}
          PRONOTE_PASS: ${{ secrets.PRONOTE_PASS }}
        run: python sync_pronote.py

      - name: Mise à jour de edt.json sur le dépôt
        run: |
          git config --local user.email "github-actions[bot]@users.noreply.github.com"
          git config --local user.name "github-actions[bot]"
          git add edt.json
          git diff --quiet && git diff --staged --quiet || (git commit -m "MAJ auto emploi du temps Pronote" && git push)