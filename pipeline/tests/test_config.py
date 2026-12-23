from building_years.config import PROJECT_ROOT, resolve_data_dir


def test_data_dir_defaults_to_data_generated(monkeypatch):
    monkeypatch.delenv("BUILDING_YEARS_DATA_DIR", raising=False)
    assert resolve_data_dir() == PROJECT_ROOT / "data" / "generated"


def test_data_dir_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("BUILDING_YEARS_DATA_DIR", str(tmp_path))
    assert resolve_data_dir() == tmp_path.resolve()
