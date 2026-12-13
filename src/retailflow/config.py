import json
from pathlib import Path


def load_client_config(
    client_config_dir: Path,
    config_filename: str
) -> dict:
    """
    Load a client's JSON configuration file.
    """

    config_path = client_config_dir / config_filename

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)
