## Module

<!-- ex. : M5 – Mélange (Membre 5) ou Tâche 4 – Tableau de bord -->

## Ce qui change

-

## Vérifications

- [ ] Test à la main de mon module OK (`pytest modules/mX_nom`, sans `skip`)
- [ ] `python -m orchestrator.run_all reference` tourne sans erreur
- [ ] `python tools/validate_contract.py reference` : tout OK
- [ ] `pytest` : aucun échec
- [ ] Je n'ai modifié que mon dossier, ma page et les fichiers de ma tâche commune (sinon : issue liée)
- [ ] Ligne d'avancement mise à jour dans le README (icône « à faire » → « fini » ou « en retard »)
- [ ] CI verte → je fusionne moi-même ma Pull Request (`gh pr merge --squash --delete-branch`)
