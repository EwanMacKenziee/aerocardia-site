import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from scout.config import ComplianceConfig


@pytest.fixture
def compliance_cfg() -> ComplianceConfig:
    return ComplianceConfig.load(Path(__file__).resolve().parents[1] / "compliance.yaml")
