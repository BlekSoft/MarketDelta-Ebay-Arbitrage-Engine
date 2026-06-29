import json
from loguru import logger
from utils.project_root import PROJECT_ROOT
from typing import Any

folderpath = PROJECT_ROOT / "data"

def dict_to_json_load(json_name: str) -> dict:
    """Loads a JSON file as a dictionary, returning an empty dictionary if the file is missing, empty, or malformed."""
    filepath = folderpath / f"{json_name}.json"

    if not filepath.exists():
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:  # Datei ist leer
                return {}
            return json.loads(content)
    except json.JSONDecodeError:  # Datei beschädigt
        logger.error(f"Datei {filepath} beschädigt. (dict_to_json_load)")
        return {}

def list_to_json_load(json_name: str) -> list:
    """Loads a JSON file as a list, returning an empty list if the file is missing, empty, or malformed."""
    filepath = folderpath / f"{json_name}.json"

    if not filepath.exists():
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except json.JSONDecodeError:
        logger.error(
            f"Datei {filepath} beschädigt. (list_to_json_load)")
        return []

def save_json(json_name: str, data_name: Any) -> None:
    """Serializes and writes arbitrary data structures to a designated JSON target destination with pretty-print indentation."""
    filepath = folderpath / f"{json_name}.json"

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data_name, f, indent=4)

def delete_json(json_name: str) -> None:
    """Deletes a targeted JSON file from disk, catching and logging filesystem and existence execution exceptions."""
    filepath = folderpath / f"{json_name}.json"

    try:
        filepath.unlink()
    except FileNotFoundError:
        logger.error("File konnte nicht gefunden werden (def delete_json)")
    except Exception as e:
        logger.error(f"{json_name} konnte nicht gelöscht werden: {e}")

def load_flag(json_name: str, flag_name: str) -> bool:
    """Retrieves a specific boolean configuration flag state from a target state JSON structure."""
    filepath = folderpath / f"{json_name}.json"

    if not filepath.exists():
        return False
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get(flag_name, False)
    except:
        return False

def save_flag(flag_value: bool, json_name: str, flag_name: str) -> None:
    """Updates or injects a key-value boolean control flag entry within a persistent tracking state JSON file."""
    current_flags = dict_to_json_load(json_name)
    current_flags[flag_name] = flag_value
    save_json(json_name, current_flags)