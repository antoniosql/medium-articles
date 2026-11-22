-- FraSoHome tables for the metric view demo.
-- __CATALOG__, __SCHEMA__ and __VOLUME__ are replaced by `ossie-dbx deploy`.
-- CSVs are read as strings and cast with try_ functions, so the dataset's intentional errors
-- (empty dates, inconsistent case, padded IDs, a duplicated product) do not stop the load.

CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.raw_fact_transacciones AS
SELECT * FROM read_files('/Volumes/__CATALOG__/__SCHEMA__/__VOLUME__/fact_transacciones.csv',
  format => 'csv', header => true, inferSchema => false);

CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.raw_productos AS
SELECT * FROM read_files('/Volumes/__CATALOG__/__SCHEMA__/__VOLUME__/productos.csv',
  format => 'csv', header => true, inferSchema => false);

CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.raw_tiendas AS
SELECT * FROM read_files('/Volumes/__CATALOG__/__SCHEMA__/__VOLUME__/tiendas.csv',
  format => 'csv', header => true, inferSchema => false);

CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.fact_movimientos AS
SELECT
  fact_id,
  CAST(try_to_timestamp(fecha_movimiento) AS DATE)                    AS fecha,
  canal_movimiento                                                     AS canal,
  tipo_movimiento,
  NULLIF(CONCAT(UPPER(SUBSTR(LOWER(TRIM(categoria)), 1, 1)),
                SUBSTR(LOWER(TRIM(categoria)), 2)), '')                AS categoria,
  NULLIF(TRIM(product_id_std), '')                                     AS product_id,
  NULLIF(TRIM(store_id_std), '')                                       AS store_id,
  NULLIF(TRIM(doc_id_std), '')                                         AS doc_id,
  COALESCE(try_cast(importe_abs_num AS DECIMAL(18, 2)), 0)             AS importe_abs,
  COALESCE(try_cast(importe_signed_num AS DECIMAL(18, 2)), 0)          AS importe_signed
FROM __CATALOG__.__SCHEMA__.raw_fact_transacciones;

-- One row per product: P1030 appears twice in the source. A many-to-one join on a duplicated key
-- would silently pick one of the rows, so the duplicate is removed here, in the data layer.
CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.dim_productos AS
SELECT product_id, marca FROM (
  SELECT TRIM(product_id) AS product_id, TRIM(marca) AS marca,
         ROW_NUMBER() OVER (PARTITION BY TRIM(product_id) ORDER BY fecha_alta_catalogo) AS rn
  FROM __CATALOG__.__SCHEMA__.raw_productos)
WHERE rn = 1;

-- One row per store: 'S003 ' (trailing space) duplicates S003; regions come in mixed case.
CREATE OR REPLACE TABLE __CATALOG__.__SCHEMA__.dim_tiendas AS
SELECT store_id, region FROM (
  SELECT TRIM(store_id) AS store_id, INITCAP(TRIM(region)) AS region,
         ROW_NUMBER() OVER (PARTITION BY TRIM(store_id) ORDER BY store_id) AS rn
  FROM __CATALOG__.__SCHEMA__.raw_tiendas)
WHERE rn = 1;
