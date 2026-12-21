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
