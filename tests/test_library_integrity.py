"""Integrity checks for the published preset and amplifier catalogs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubebaby import protocol as P


def test_top100_manifest_matches_all_preset_files():
    folder = ROOT / "Presets" / "Top 100"
    manifest = json.loads((folder / "top100_manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]

    assert manifest["count"] == 100
    assert len(items) == 100
    assert [item["rank"] for item in items] == list(range(1, 101))
    filenames = [item["file"] for item in items]
    assert len(filenames) == len(set(filenames))

    for item in items:
        path = folder / item["file"]
        assert path.is_file(), f"Missing preset: {path.name}"
        preset = json.loads(path.read_text(encoding="utf-8"))
        assert preset.get("format") == "cuvave-preset-studio-preset-v1"
        params = preset.get("params")
        assert isinstance(params, dict)
        assert set(params) == set(P.PARAM_NAMES), f"Invalid parameter set: {path.name}"
        assert all(isinstance(params[name], int) for name in P.PARAM_NAMES)
        assert P.clamp_params(params) == params, f"Out-of-range parameter: {path.name}"


def test_amplifier_catalog_is_valid_and_has_unique_ids():
    catalog = json.loads((ROOT / "AmpCatalog" / "catalogo.json").read_text(encoding="utf-8"))
    assert len(catalog) == 100
    ids = [item["id"] for item in catalog]
    assert len(ids) == len(set(ids))
    assert all(item.get("name") and item.get("model") for item in catalog)


if __name__ == "__main__":
    test_top100_manifest_matches_all_preset_files()
    test_amplifier_catalog_is_valid_and_has_unique_ids()
    print("OK: manifesto Top 100, presets e catálogo de amplificadores íntegros.")
