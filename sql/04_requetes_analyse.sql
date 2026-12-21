-- Requetes d'analyse sur l'entrepot sid_data
-- Le CA ne compte que les ventes VALIDEE (voir docs/regles_nettoyage.md)
-- Fichier sans accents pour eviter les problemes d'encodage sous Windows


\echo '1. CA global'
SELECT SUM(montant_net)             AS ca_global,
       COUNT(DISTINCT numero_vente) AS nb_ventes,
       COUNT(*)                     AS nb_lignes
FROM sid_data.fait_ventes
WHERE statut_vente = 'VALIDEE';


\echo '2. CA par magasin'
-- LEFT JOIN : un magasin sans vente apparait quand meme, avec un CA de 0.
-- Le filtre sur le statut est dans le ON : dans le WHERE, il supprimerait ces magasins.
SELECT m.code_magasin, m.nom_magasin, m.ville,
       COALESCE(SUM(f.montant_net), 0) AS ca
FROM sid_data.dim_magasin m
LEFT JOIN sid_data.fait_ventes f
       ON f.id_magasin = m.id_magasin
      AND f.statut_vente = 'VALIDEE'
GROUP BY m.id_magasin, m.code_magasin, m.nom_magasin, m.ville
ORDER BY ca DESC;


\echo '3. Top 10 des categories par CA'
-- La sous-requete calcule le CA global pour obtenir la part de chaque categorie.
SELECT p.categorie,
       SUM(f.montant_net) AS ca,
       ROUND(100 * SUM(f.montant_net) / (
           SELECT SUM(montant_net)
           FROM sid_data.fait_ventes
           WHERE statut_vente = 'VALIDEE'
       ), 1) AS part_pct
FROM sid_data.fait_ventes f
JOIN sid_data.dim_produit p ON p.id_produit = f.id_produit
WHERE f.statut_vente = 'VALIDEE'
GROUP BY p.categorie
ORDER BY ca DESC
LIMIT 10;


\echo '4. Top 20 des produits en quantite'
-- On regroupe par code_produit : les versions SCD2 d'un produit sont additionnees.
SELECT p.code_produit,
       MAX(p.libelle_produit) AS libelle,
       MAX(p.unite_mesure)    AS unite,
       SUM(f.quantite)        AS quantite_vendue
FROM sid_data.fait_ventes f
JOIN sid_data.dim_produit p ON p.id_produit = f.id_produit
WHERE f.statut_vente = 'VALIDEE'
GROUP BY p.code_produit
ORDER BY quantite_vendue DESC, p.code_produit
LIMIT 20;


\echo '5. CA mensuel'
-- DATE_TRUNC ramene chaque date au premier jour de son mois.
SELECT TO_CHAR(DATE_TRUNC('month', d.date_complete), 'MM/YYYY') AS mois,
       SUM(f.montant_net)             AS ca,
       COUNT(DISTINCT f.numero_vente) AS nb_ventes
FROM sid_data.fait_ventes f
JOIN sid_data.dim_date d ON d.id_date = f.id_date
WHERE f.statut_vente = 'VALIDEE'
GROUP BY DATE_TRUNC('month', d.date_complete)
ORDER BY DATE_TRUNC('month', d.date_complete);


\echo '6. Panier moyen par magasin'
-- Un ticket a plusieurs lignes : on calcule d'abord le total de chaque ticket,
-- puis la moyenne de ces totaux.
WITH tickets AS (
    SELECT numero_vente, id_magasin, SUM(montant_net) AS total_ticket
    FROM sid_data.fait_ventes
    WHERE statut_vente = 'VALIDEE'
    GROUP BY numero_vente, id_magasin
)
SELECT m.code_magasin, m.nom_magasin,
       COUNT(*)                      AS nb_tickets,
       ROUND(AVG(t.total_ticket), 2) AS panier_moyen
FROM tickets t
JOIN sid_data.dim_magasin m ON m.id_magasin = t.id_magasin
GROUP BY m.id_magasin, m.code_magasin, m.nom_magasin
ORDER BY panier_moyen DESC;


\echo '7. Clients ayant le plus achete'
-- est_reference ecarte "Client inconnu" et les codes CLI00501 a CLI00510.
-- HAVING filtre apres le regroupement : au moins 2 achats.
SELECT c.code_client, c.nom, c.prenom, c.ville,
       COUNT(DISTINCT f.numero_vente) AS nb_achats,
       SUM(f.montant_net)             AS total_achats
FROM sid_data.fait_ventes f
JOIN sid_data.dim_client c ON c.id_client = f.id_client
WHERE f.statut_vente = 'VALIDEE'
  AND c.est_reference
GROUP BY c.id_client, c.code_client, c.nom, c.prenom, c.ville
HAVING COUNT(DISTINCT f.numero_vente) >= 2
ORDER BY total_achats DESC
LIMIT 10;


\echo '8. Produits sous le stock minimum'
-- ROW_NUMBER numerote les releves du plus recent au plus ancien :
-- on ne garde que le dernier connu pour chaque couple magasin / produit.
WITH releves AS (
    SELECT s.*, d.date_fr,
           ROW_NUMBER() OVER (
               PARTITION BY s.id_magasin, s.id_produit
               ORDER BY s.id_date DESC
           ) AS rang
    FROM sid_data.fait_stocks s
    JOIN sid_data.dim_date d ON d.id_date = s.id_date
)
SELECT m.code_magasin, p.code_produit, p.libelle_produit,
       r.date_fr AS dernier_releve,
       r.quantite_stock, r.stock_minimum,
       r.stock_minimum - r.quantite_stock AS manque
FROM releves r
JOIN sid_data.dim_magasin m ON m.id_magasin = r.id_magasin
JOIN sid_data.dim_produit p ON p.id_produit = r.id_produit
WHERE r.rang = 1
  AND r.quantite_stock < r.stock_minimum
ORDER BY manque DESC, m.code_magasin, p.code_produit;


\echo '9. Evolution du CA'
-- LAG(ca) lit la ligne precedente (mois precedent).
-- LAG(ca, 12) remonte de 12 lignes : le meme mois un an plus tot, la vraie periode comparable.
-- Cela suppose qu'aucun mois ne manque, ce qui est le cas ici.
-- NULLIF evite une division par zero.
WITH ca_mensuel AS (
    SELECT DATE_TRUNC('month', d.date_complete) AS mois,
           SUM(f.montant_net) AS ca
    FROM sid_data.fait_ventes f
    JOIN sid_data.dim_date d ON d.id_date = f.id_date
    WHERE f.statut_vente = 'VALIDEE'
    GROUP BY DATE_TRUNC('month', d.date_complete)
),
comparaison AS (
    SELECT mois, ca,
           LAG(ca)     OVER (ORDER BY mois) AS ca_mois_prec,
           LAG(ca, 12) OVER (ORDER BY mois) AS ca_annee_prec
    FROM ca_mensuel
)
SELECT TO_CHAR(c.mois, 'MM/YYYY') AS mois,
       c.ca, c.ca_mois_prec,
       ROUND(100 * (c.ca - c.ca_mois_prec) / NULLIF(c.ca_mois_prec, 0), 1)   AS evol_mois_pct,
       c.ca_annee_prec,
       ROUND(100 * (c.ca - c.ca_annee_prec) / NULLIF(c.ca_annee_prec, 0), 1) AS evol_annee_pct
FROM comparaison c
ORDER BY c.mois;


\echo '10. Classement des magasins par annee'
-- PARTITION BY recommence le classement a chaque annee.
-- En cas d'egalite, RANK saute des places (1, 2, 2, 4) et DENSE_RANK non (1, 2, 2, 3).
WITH ca_magasin AS (
    SELECT EXTRACT(YEAR FROM d.date_complete) AS annee,
           m.code_magasin, m.nom_magasin,
           SUM(f.montant_net) AS ca
    FROM sid_data.fait_ventes f
    JOIN sid_data.dim_date d    ON d.id_date = f.id_date
    JOIN sid_data.dim_magasin m ON m.id_magasin = f.id_magasin
    WHERE f.statut_vente = 'VALIDEE'
    GROUP BY EXTRACT(YEAR FROM d.date_complete), m.code_magasin, m.nom_magasin
)
SELECT annee, code_magasin, nom_magasin, ca,
       RANK()       OVER (PARTITION BY annee ORDER BY ca DESC) AS rang,
       DENSE_RANK() OVER (PARTITION BY annee ORDER BY ca DESC) AS rang_dense
FROM ca_magasin
ORDER BY annee, rang;
