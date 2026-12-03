"""A — test cho huiscore. Bổ sung khi có huiscore/engine.py và scorecard.json (Bước 3.6, 3.8)."""

import pytest

import huiscore


def test_package_importable():
    assert huiscore.__version__


@pytest.mark.skip(reason="A: chờ huiscore.engine (Bước 3.6)")
def test_engine_implements_contract():
    from api.contracts import RiskEngineProtocol
    from huiscore.engine import RiskEngine

    assert isinstance(RiskEngine(), RiskEngineProtocol)
