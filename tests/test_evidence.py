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


def test_parent_name_inside_payee_name_counts_as_name_evidence():
    md = "Amazon Web Services is a segment of the Company and offers cloud computing services to customers."
    assert evidence.verify(FakeClient(md), "https://x", "Amazon Web Services", "Amazon.com, Inc.")["status"] == "verified_by_name"
