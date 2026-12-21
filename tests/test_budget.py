import json

import pytest

from supplier_exposure.client import Budget, BudgetExceeded, Nimble

OK = (200, {}, json.dumps({"results": []}))


def test_budget_blocks_the_call_before_it_is_made(tmp_path):
    calls = []
    c = Nimble(api_key="k", cache_dir=tmp_path, transport=lambda *a: calls.append(a) or OK, budget=Budget(api_calls=1))
    c.search("one")
    with pytest.raises(BudgetExceeded):
        c.search("two")
    assert len(calls) == 1


def test_cached_calls_do_not_spend_budget(tmp_path):
    c = Nimble(api_key="k", cache_dir=tmp_path, transport=lambda *a: OK, budget=Budget(api_calls=1))
    c.search("same")
    c.search("same")
    assert c.budget.billed["api_calls"] == 1


def test_unreadable_page_is_a_result_not_a_crash(tmp_path):
    c = Nimble(api_key="k", cache_dir=tmp_path, transport=lambda *a: (404, {}, "gone"))
    assert c.extract("https://x")["status"] == "error"
