from supplier_exposure import evidence


class FakeClient:
    def __init__(self, md=None):
        self.md = md

    def extract(self, url):
        return {"data": {"markdown": self.md} if self.md else {}}


def test_verified_needs_both_names_and_a_relationship_cue():
    md = "Press room.\n\nIBM completes acquisition of HashiCorp, creating an end-to-end hybrid cloud platform in 2025.\n\nUnrelated."
    v = evidence.verify(FakeClient(md), "https://x/y", "HashiCorp", "IBM")
    assert v["status"] == "verified" and v["year"] == 2025 and "HashiCorp" in v["quote"]


def test_page_that_names_only_one_company_is_not_verification():
    md = "HashiCorp makes infrastructure software used by many teams around the world.\n\nIBM sells many things."
    assert evidence.verify(FakeClient(md), "https://x", "HashiCorp", "IBM")["status"] == "no_supporting_quote"


def test_unreachable_page_is_reported_not_trusted():
    assert evidence.verify(FakeClient(None), "https://x", "A Co", "B Co")["status"] == "unreachable"


def test_missing_url_is_a_distinct_status():
    assert evidence.verify(FakeClient("x"), None, "A", "B")["status"] == "no_url"


def test_shared_token_does_not_establish_parentage():
    md = "Amazon Web Services is a segment of the Company and offers cloud computing services to customers."
    assert evidence.verify(FakeClient(md), "https://x", "Amazon Web Services", "Amazon.com, Inc.")["status"] == "no_supporting_quote"


def test_prior_unseen_challenges_now_regressions():
    import json
    from pathlib import Path
    rows = []
    for fixture in ("evidence_a.json", "evidence_b.json", "evidence_c.json"):
        rows += json.loads((Path(__file__).parent / "fixtures" / fixture).read_text())
    assert len(rows) == 34
    for row in rows:
        result = evidence.verify(FakeClient(row["text"]), "https://example.org", row["payee"], row["parent"])
        assert (result["status"] == "verified") == row["supports"], row


def test_subject_direction_and_deal_status():
    for sentence in (
        "Meridian did not acquire Riverton at any point.",
        "Riverton acquired Meridian in March 2026.",
        "Meridian's acquisition of Riverton was terminated.",
        "Riverton will become a subsidiary of Meridian after closing.",
        "Meridian and Riverton have completed a sales conference.",
    ):
        assert evidence.verify(FakeClient(sentence), "https://example.org", "Riverton", "Meridian")["status"] == "no_supporting_quote"
