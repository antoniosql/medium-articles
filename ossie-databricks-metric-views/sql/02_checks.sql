-- Reference figures with plain SQL, then the same figures through the metric view.
-- `ossie-dbx deploy` runs the first two queries and compares them.

-- name: reference
SELECT
  SUM(CASE WHEN tipo_movimiento = 'VENTA' THEN importe_abs ELSE 0 END)       AS gross_sales,
  SUM(CASE WHEN tipo_movimiento = 'DEVOLUCION' THEN importe_abs ELSE 0 END)  AS returns_amount,
  SUM(CASE WHEN tipo_movimiento = 'VENTA' THEN importe_abs ELSE 0 END)
    - SUM(CASE WHEN tipo_movimiento = 'DEVOLUCION' THEN importe_abs ELSE 0 END) AS net_sales,
  SUM(importe_signed)                                                         AS signed_amount
FROM __CATALOG__.__SCHEMA__.fact_movimientos;

-- name: metric_view
SELECT
  MEASURE(gross_sales)    AS gross_sales,
  MEASURE(returns_amount) AS returns_amount,
  MEASURE(net_sales)      AS net_sales
FROM __CATALOG__.__SCHEMA__.sales_mv;

-- name: by_channel
SELECT canal, MEASURE(net_sales) AS net_sales, MEASURE(return_rate) AS return_rate
FROM __CATALOG__.__SCHEMA__.sales_mv
GROUP BY ALL
ORDER BY canal;

-- name: yoy_2025
SELECT mes, MEASURE(net_sales_month) AS net_sales, MEASURE(net_sales_py) AS net_sales_py,
       MEASURE(yoy_growth_pct) AS yoy_growth_pct
FROM __CATALOG__.__SCHEMA__.sales_mv
WHERE anio = 2025
GROUP BY ALL
ORDER BY mes;
