from pathlib import Path
import json


def test_manifest_matches_skill_files():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "skills" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "1.0"
    for item in manifest["skills"]:
        path = root / item["path"]
        assert path.is_file()
        text = path.read_text(encoding="utf-8")
        assert f"name: {item['name']}" in text
        assert f"version: {item['version']}" in text
        assert f"release: {item['release']}" in text
