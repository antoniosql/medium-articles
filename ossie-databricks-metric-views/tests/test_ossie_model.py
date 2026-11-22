import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
MODEL = yaml.safe_load((ROOT / "ossie" / "frasohome_sales.ossie.yaml").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "vendor" / "ossie-schema-0.3.0.dev0.json").read_text(encoding="utf-8"))


def _validator():
    jsonschema = pytest.importorskip("jsonschema")
    return jsonschema.Draft202012Validator(SCHEMA)


def test_model_is_valid_against_the_converter_schema():
    errors = list(_validator().iter_errors(MODEL))
    assert errors == [], [e.message for e in errors]


def test_the_fabric_version_is_rejected_by_the_converter_schema():
    fabric_flavour = dict(MODEL, version="0.2.0.dev0")
    messages = [e.message for e in _validator().iter_errors(fabric_flavour)]
    assert any("0.3.0.dev0" in m for m in messages)


def test_metrics_do_not_accept_a_label():
    model = yaml.safe_load(yaml.safe_dump(MODEL))
    model["datasets"][0]["metrics"][0]["label"] = "Gross sales"
    assert list(_validator().iter_errors(model))
