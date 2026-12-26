-- decision: MDR-0001
SELECT DISTINCT p.customer_id, c.region
FROM purchases AS p
JOIN customers AS c USING (customer_id)
WHERE NOT p.returned
  AND p.purchase_date > CURRENT_DATE - INTERVAL 12 MONTH
