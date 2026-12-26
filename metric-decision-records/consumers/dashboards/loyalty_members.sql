SELECT region, COUNT(*) AS members
FROM customers
WHERE membership_end >= CURRENT_DATE
GROUP BY region
