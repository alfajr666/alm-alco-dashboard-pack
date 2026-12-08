import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from alm_alco import attribution, data, kpis, pipeline  # noqa: E402


@pytest.fixture(scope="session")
def summaries():
    return data.load_upstream()


@pytest.fixture(scope="session")
def inputs():
    return data.build_attribution_inputs(data.load_mandiri_raw())


@pytest.fixture(scope="session")
def limits():
    return data.load_limits()


@pytest.fixture(scope="session")
def att(inputs):
    return attribution.decompose_nii(inputs)


@pytest.fixture(scope="session")
def kpi_rows(summaries, inputs, limits):
    reg, ill = limits
    return kpis.build_kpis(summaries, inputs, reg, ill, data.load_bca_nii_base())


@pytest.fixture(scope="session")
def result(tmp_path_factory):
    return pipeline.run(outputs=tmp_path_factory.mktemp("out"), write=False)


def load_vendored(name):
    return json.loads((ROOT / "data" / "raw" / "upstream" / name).read_text())
