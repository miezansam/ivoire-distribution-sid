# Questions d'approfondissement

## 1. Chargement incrémental

Recharger tout l'entrepôt chaque nuit marche avec 4 000 lignes, mais pas avec des millions. `load_dwh.py` n'ajoute donc que ce qui est nouveau :

- **Faits** : on lit les identifiants déjà présents dans l'entrepôt (`id_ligne`, `id_stock`) et on n'insère que les autres.
- **Clients et magasins** : `INSERT ... ON CONFLICT DO UPDATE`. Un code déjà connu est mis à jour, un nouveau est ajouté.
- **Statut des ventes** : une vente `EN COURS` peut devenir `VALIDEE` ou `ANNULEE` après son chargement. On met donc à jour le statut des ventes déjà présentes, sinon le CA deviendrait faux.

Nous avons préféré filtrer sur l'identifiant plutôt que sur la date : une vente saisie en retard, avec une date ancienne, serait oubliée avec un filtre sur la date.

L'extraction et le nettoyage restent complets, car les fichiers CSV contiennent à chaque fois toutes les données.

Limite : une ligne déjà chargée dont la quantité ou le prix est corrigé dans la source n'est pas modifiée, et une ligne supprimée de la source reste dans l'entrepôt. Les contrôles du nombre de lignes et des montants signalent ces cas. On peut alors tout reconstruire avec `python etl/main.py --complet`, mais cette option efface aussi l'historique des produits.

## 2. Historique des produits (SCD de type 2)

Quand le prix d'un produit change, on ne remplace pas l'ancien prix, sinon on ne saurait plus à quel tarif il était vendu avant. La fonction `mettre_a_jour_produits` compare `new_data.produits` à la version courante :

1. si le prix d'achat, le prix de vente, la catégorie ou le fournisseur a changé, l'ancienne version est fermée (`date_fin` = hier, `est_courant` = faux) ;
2. une nouvelle version est ouverte à la date du jour ;
3. pour les autres colonnes (libellé, marque, unité), on corrige sur place, car ce sont des corrections et pas de vrais changements.

Chaque vente est reliée à la version valable le jour de la vente.

Exemple obtenu en changeant le prix du produit PRD0026 pour un test :

| id_produit | code_produit | prix_vente | date_debut | date_fin | est_courant |
|---|---|---|---|---|---|
| 26 | PRD0026 | 47163.32 | 1900-01-01 | veille du test | faux |
| 121 | PRD0026 | 9999.00 | jour du test | | vrai |

Les anciennes ventes restent liées à la version 26, les nouvelles vont sur la version 121. La première version commence au 01/01/1900, car nous ne connaissons pas l'historique d'avant le projet.

## 3. Traçabilité des rejets

Aucune ligne n'est supprimée en silence. Chaque ligne rejetée est dans `new_data.rejets` avec sa table, sa clé, le motif, la ligne d'origine complète et la date. Le bilan tombe juste :

8725 lignes lues = 6771 chargées + 1887 rejetées + 67 doublons exacts retirés

Pour voir les motifs :

```sql
SELECT table_source, motif, COUNT(*) AS nb
FROM new_data.rejets
GROUP BY table_source, motif
ORDER BY nb DESC;
```

Le responsable des données peut ainsi corriger la source. Au lancement suivant, les lignes corrigées passent.

## 4. Réconciliation du chiffre d'affaires

`controles.py` compare `new_data` et `sid_data` après chaque chargement : nombre de lignes de vente, nombre de relevés de stock, montant total et CA validé. Les nombres doivent être identiques, les montants peuvent différer de 1 F.

Résultat : 306 234 366,42 F en staging et 306 234 366,48 F dans l'entrepôt. Les 6 centimes viennent des arrondis, car l'entrepôt arrondit le montant brut puis le montant net.

Si un contrôle échoue, `main.py` s'arrête avec une erreur et l'écrit dans `new_data.etl_log`.

## 5. Planification quotidienne

Le fichier `lancer_etl.bat` lance la chaîne et écrit les messages dans `output/etl.log`. Le Planificateur de tâches de Windows peut l'exécuter chaque nuit à 2 h :

```
schtasks /Create /TN "ETL Ivoire Distribution" /TR "C:\chemin\vers\ivoire-distribution\lancer_etl.bat" /SC DAILY /ST 02:00
```

L'ordinateur doit être allumé et Docker démarré. Sous Linux, l'équivalent avec cron serait :

```
0 2 * * * cd /chemin/ivoire-distribution && .venv/bin/python etl/main.py >> output/etl.log 2>&1
```

En cas d'échec, `main.py` renvoie le code 1, visible dans le Planificateur. Le détail est dans `output/etl.log` et dans la table `new_data.etl_log`.
