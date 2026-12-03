from pathlib import Path
from typing import Any

import pytest
import yaml

OPENAPI_PATH = Path(__file__).resolve().parents[2] / "specs" / "contracts" / "openapi.yaml"


@pytest.fixture(scope="session")
def openapi_spec() -> dict[str, Any]:
    with OPENAPI_PATH.open(encoding="utf-8") as spec_file:
        spec: dict[str, Any] = yaml.safe_load(spec_file)
    return spec
