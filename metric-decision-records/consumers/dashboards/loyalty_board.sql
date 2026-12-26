SELECT COUNT(*) AS total
FROM customers
WHERE membership_end >= CURRENT_DATE
