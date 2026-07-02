from pathlib import Path
import importlib.util


ZIP_FOLDER_PATH = Path(__file__).resolve().parent.parent / "zip_folder.py"
SPEC = importlib.util.spec_from_file_location("zip_folder", ZIP_FOLDER_PATH)
zip_folder = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(zip_folder)


def test_should_exclude_packaging_noise_without_gitignore():
    assert zip_folder.should_exclude_path(".DS_Store", None) is True
    assert zip_folder.should_exclude_path(".pytest_cache", None) is True
    assert zip_folder.should_exclude_path(".pytest_cache/v/cache/nodeids", None) is True
    assert zip_folder.should_exclude_path("__pycache__", None) is True
    assert zip_folder.should_exclude_path("__pycache__/main.cpython-312.pyc", None) is True
    assert zip_folder.should_exclude_path(".venv", None) is True
    assert zip_folder.should_exclude_path(".venv/bin/python", None) is True
