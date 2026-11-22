from pathlib import Path

import yaml

from ossie_dbx.portability import metric_outcomes, version_findings

ROOT = Path(__file__).resolve().parents[1]
MODEL = yaml.safe_load((ROOT / "ossie" / "frasohome_sales.ossie.yaml").read_text(encoding="utf-8"))
BY_NAME = {o.obj: o for o in metric_outcomes(MODEL)}


def test_dataset_metrics_with_sql_become_measures():
    for name in ("gross_sales", "returns_amount", "net_sales", "signed_amount", "orders"):
        assert BY_NAME[f"movimientos.{name}"].databricks == "measure"


def test_dax_only_metric_is_dropped_on_databricks_and_kept_on_fabric():
    py = BY_NAME["movimientos.net_sales_py"]
    assert py.databricks.startswith("dropped")
    assert py.fabric.startswith("DAX measure")


def test_sql_only_metric_is_omitted_on_fabric():
    assert BY_NAME["movimientos.signed_amount"].fabric.startswith("omitted")


def test_model_scoped_metric_and_relationships_stay_in_the_ossie_file():
    assert BY_NAME["net_sales_per_store"].databricks == "stays in the Ossie file"
    assert BY_NAME["movimientos_to_productos"].databricks.startswith("stays in the Ossie file")


def test_one_file_cannot_satisfy_both_versions():
    assert len(version_findings(MODEL)) == 1
    assert "Fabric" in version_findings(MODEL)[0]
