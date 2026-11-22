# Data

Copies of three FraSoHome CSVs (the `retail_omnicanal` case). FraSoHome is a fictional home-furnishing
retailer with synthetic data and intentional errors: padded IDs, mixed-case categories and regions,
a duplicated product, a duplicated store and dates outside the expected range. The canonical files live in
`antoniosql/frasohome-demos`, folder `datos/retail_omnicanal/raw_csv/`.

| File | Rows | Used for |
| --- | --- | --- |
| `fact_transacciones.csv` | 4,973 | Sales and return lines, POS and online |
| `productos.csv` | 101 | Product dimension (brand) |
| `tiendas.csv` | 8 | Store dimension (region) |
