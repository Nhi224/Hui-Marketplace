"""B — test cho huirec. Bổ sung khi có huirec/engine.py, segments.json, topk_cache.parquet (Bước 4.7)."""

import pytest

import huirec


def test_package_importable():
    assert huirec.__version__


@pytest.mark.skip(reason="B: chờ huirec.engine (Bước 4.7)")
def test_engine_implements_contract():
    from api.contracts import RecEngineProtocol
    from huirec.engine import RecEngine

    assert isinstance(RecEngine(), RecEngineProtocol)
