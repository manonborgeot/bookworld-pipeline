-- ============================================================
-- queries.sql – Requêtes d'extraction du projet BookWorld
-- Base source : data/bookworld_reference.db (SQLite)
-- Ces requêtes sont exécutées par extract_reference() dans pipeline.py
-- ============================================================

-- Requête avec filtre : je regarde uniquement les canaux actifs
-- Le canal AFF (inactif) n'a aucune vente : il est exclu de la dimension channels.
-- Si une vente arrivait sur un canal inactif, la clé étrangère de la base finale la bloquerait.
SELECT channel_code, channel_name, acquisition_cost_gbp, channel_group, is_active
FROM channels
WHERE is_active = 1;

-- Requête d'enrichissement : je récupère le nom du pays (absent du CSV des ventes)
-- La colonne is_active n'est pas utilisée (Portugal marqué inactif mais avec 20 ventes).
-- Le code NL, absent du référentiel, est complété dans pipeline.py (CORRECTIONS).
SELECT country_code, country_name, currency_code
FROM countries;

-- ============================================================
-- Requêtes d'analyse – Base finale : bookworld_final.db
-- ============================================================

-- CA net en GBP et nombre de commandes par canal de vente
SELECT 
c.channel_code, 
c.channel_name, 
ROUND(SUM(s.revenue_gbp),2) AS total_net_revenue_gbp, 
COUNT(s.order_id) AS total_orders
FROM sales as s
JOIN channels as c 
ON s.channel_code = c.channel_code
GROUP BY c.channel_code, c.channel_name
ORDER BY total_net_revenue_gbp DESC;

-- Vérification croisée : total = 240 commandes et 20 058,94 £, identique à sales_by_country.