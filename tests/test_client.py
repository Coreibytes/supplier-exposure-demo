import json

import pytest

from supplier_exposure.client import AllowanceExhausted, Nimble, NimbleError


def make(responses, tmp_path):
    calls = []

    def transport(method, path, body):
        calls.append((method, path))
        return responses.pop(0)

    return Nimble(api_key="k", cache_dir=tmp_path, transport=transport, sleep=lambda s: calls.append(("sleep", s))), calls


OK = (200, {}, json.dumps({"results": [], "total_results": 0}))


def test_retries_429_using_retry_after(tmp_path):
    c, calls = make([(429, {"Retry-After": "3"}, "slow down"), OK], tmp_path)
    c.search("x")
    assert ("sleep", 3.0) in calls


def test_402_fails_fast_and_is_not_retried(tmp_path):
    c, calls = make([(402, {}, "allowance used")], tmp_path)
    with pytest.raises(AllowanceExhausted):
        c.search("x")
    assert len(calls) == 1


def test_4xx_is_an_error_not_a_retry(tmp_path):
    c, calls = make([(422, {}, "bad query")], tmp_path)
    with pytest.raises(NimbleError):
        c.search("x")
    assert len(calls) == 1


def test_cache_means_second_call_is_free(tmp_path):
    c, calls = make([OK], tmp_path)
    c.search("same")
    c.search("same")
    assert len(calls) == 1 and c.usage.cache_hits == 1 and c.usage.search_calls["lite"] == 2


def test_replay_mode_never_hits_network(tmp_path):
    c, _ = make([], tmp_path)
    c.replay = True
    with pytest.raises(FileNotFoundError):
        c.search("never cached")
