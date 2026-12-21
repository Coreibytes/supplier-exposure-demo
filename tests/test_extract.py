from supplier_exposure import extract


def r(url, text):
    return {"url": url, "title": "", "description": text}


def test_key_strips_suffix_and_dotcom():
    assert extract.key("Amazon.com, Inc.") == "amazon"
    assert extract.key("The Salesforce Corporation") == "salesforce"


def test_two_domains_agree_is_sufficient():
    f = extract.findings("Splunk", [r("https://a.com/x", "Splunk is a subsidiary of Cisco Systems."),
                                    r("https://b.org/y", "Cisco acquired Splunk in 2024.")])
    assert f["top"] == "cisco" and f["top_domains"] == 2 and extract.sufficient(f)


def test_single_source_is_not_sufficient():
    f = extract.findings("Segment", [r("https://a.com/x", "Segment is owned by Twilio.")])
    assert f["top"] == "twilio" and not extract.sufficient(f)


def test_rival_claim_blocks_sufficiency():
    f = extract.findings("Acme", [r("https://a.com", "Acme is a subsidiary of Globex Corp."),
                                  r("https://b.com", "Acme is a subsidiary of Globex."),
                                  r("https://c.com", "Acme is owned by Initech."),
                                  r("https://d.com", "Acme was acquired by Initech.")])
    assert not extract.sufficient(f)


def test_payee_never_claims_itself():
    f = extract.findings("Okta", [r("https://a.com", "Okta is a company of Okta, Inc.")])
    assert f["top"] is None


def test_rename_is_not_a_parent():
    from supplier_exposure import extract
    res = [{"url": "https://a.com/x", "title": "Block, Inc. (formerly Square, Inc.) is a financial company", "description": ""},
           {"url": "https://b.org/y", "title": "Square was renamed Block in 2021; Block acquired Afterpay", "description": ""}]
    f = extract.findings("Square, Inc.", res)
    assert "block" in f["renamed_to"] and f["top"] != "block"


def test_any_rival_blocks_early_acceptance():
    from supplier_exposure import extract
    f = {"top": "dell", "top_domains": 2, "rivals": {"sophos": 1}}
    assert not extract.sufficient(f)
    assert extract.sufficient({"top": "dell", "top_domains": 2, "rivals": {}})
