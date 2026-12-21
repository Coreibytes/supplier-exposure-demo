import pytest
from supplier_exposure import scenarios


@pytest.mark.parametrize("fn", scenarios.ALL, ids=lambda f: f.__name__)
def test_scenario(fn):
    r = fn()
    assert r["passed"], r
