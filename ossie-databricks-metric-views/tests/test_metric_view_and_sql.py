from pathlib import Path

import yaml

from ossie_dbx.deploy import create_metric_view_sql, split_statements
from ossie_dbx.relationships import relationship_statements

ROOT = Path(__file__).resolve().parents[1]
VIEW = yaml.safe_load((ROOT / "metric_views" / "sales_mv.yaml").read_text(encoding="utf-8"))


def test_native_view_uses_yaml_1_1():
    assert str(VIEW["version"]) == "1.1"


def test_every_measure_has_an_expression_and_at_most_ten_synonyms():
    for measure in VIEW["measures"]:
        assert measure["expr"].strip()
        assert len(measure.get("synonyms", [])) <= 10


def test_net_sales_is_composed_from_measures_not_the_signed_amount():
    net = next(m for m in VIEW["measures"] if m["name"] == "net_sales")
    assert net["expr"] == "MEASURE(gross_sales) - MEASURE(returns_amount)"
    assert "importe_signed" not in yaml.safe_dump(VIEW)


def test_yoy_uses_a_twelve_month_offset():
    py = next(m for m in VIEW["measures"] if m["name"] == "net_sales_py")
    assert py["window"][0]["offset"] == "-12 month"


def test_create_statement_wraps_the_yaml_and_drops_comments():
    sql = create_metric_view_sql("main.s.sales_mv", "# a comment\nversion: 1.1\n")
    assert sql.startswith("CREATE OR REPLACE VIEW main.s.sales_mv\nWITH METRICS\nLANGUAGE YAML\nAS $$")
    assert "# a comment" not in sql


def test_sql_files_split_into_named_statements():
    tables = split_statements((ROOT / "sql" / "01_tables.sql").read_text(encoding="utf-8"))
    assert len(tables) == 6
    checks = dict(split_statements((ROOT / "sql" / "02_checks.sql").read_text(encoding="utf-8")))
    assert set(checks) == {"reference", "metric_view", "by_channel", "yoy_2025"}


def test_relationships_become_alter_view_statements():
    model = yaml.safe_load((ROOT / "ossie" / "frasohome_sales.ossie.yaml").read_text(encoding="utf-8"))
    statements = relationship_statements(model, "main", "frasohome_semantics")
    assert statements[0] == (
        "ALTER VIEW main.frasohome_semantics.movimientos ADD CONSTRAINT movimientos_to_productos\n"
        "  MANY TO ONE RELATIONSHIP TO main.frasohome_semantics.productos AS t\n"
        "  ON movimientos.product_id = t.product_id;"
    )
