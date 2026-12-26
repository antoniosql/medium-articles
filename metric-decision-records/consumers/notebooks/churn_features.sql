SELECT COUNT(DISTINCT customer_id) AS active_customers
FROM purchases
WHERE NOT returned AND purchase_date > CURRENT_DATE - INTERVAL 12 MONTH
