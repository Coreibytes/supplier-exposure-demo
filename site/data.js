window.DATA = {
 "total": 11130000,
 "top_payee": {
  "name": "Amazon Web Services",
  "share": 0.11680143755615453
 },
 "truth": {
  "amazon": {
   "spend": 1820000,
   "share": 0.1635
  },
  "alphabet": {
   "spend": 1540000,
   "share": 0.1384
  },
  "microsoft": {
   "spend": 1490000,
   "share": 0.1339
  },
  "salesforce": {
   "spend": 1320000,
   "share": 0.1186
  },
  "twilio": {
   "spend": 1030000,
   "share": 0.0925
  },
  "ibm": {
   "spend": 930000,
   "share": 0.0836
  },
  "datadog": {
   "spend": 820000,
   "share": 0.0737
  },
  "broadcom": {
   "spend": 760000,
   "share": 0.0683
  },
  "cisco": {
   "spend": 640000,
   "share": 0.0575
  },
  "hpe": {
   "spend": 480000,
   "share": 0.0431
  },
  "silverlake": {
   "spend": 300000,
   "share": 0.027
  }
 },
 "names": {
  "amazon": "Amazon",
  "microsoft": "Microsoft",
  "salesforce": "Salesforce",
  "ibm": "IBM",
  "broadcom": "Broadcom",
  "cisco": "Cisco",
  "hpe": "Hewlett Packard Enterprise",
  "alphabet": "Alphabet",
  "twilio": "Twilio",
  "silverlake": "Silver Lake",
  "datadog": "Datadog"
 },
 "strategies": {
  "A": {
   "correct": 18,
   "incorrect": 0,
   "missed": 2,
   "n": 20,
   "accuracy": 0.9,
   "human_review": 0,
   "groups": 12,
   "top_group": "amazon",
   "top_group_share": 0.1635,
   "group_spend": {
    "amazon": 1820000,
    "alphabet": 1540000,
    "microsoft": 1490000,
    "salesforce": 1320000,
    "ibm": 930000,
    "datadog": 820000,
    "broadcom": 760000,
    "cisco": 640000,
    "twilio": 580000,
    "hpe": 480000,
    "segment": 450000,
    "qualtrics": 300000
   },
   "seconds": 71.9,
   "usage": {
    "search_calls": {
     "lite": 20,
     "standard": 0
    },
    "agent_runs": {},
    "cache_hits": 20
   },
   "cost_usd": 0.022,
   "cost_per_correct_usd": 0.0012,
   "label": "Basic search"
  },
  "B": {
   "correct": 20,
   "incorrect": 0,
   "missed": 0,
   "n": 20,
   "accuracy": 1.0,
   "human_review": 0,
   "groups": 11,
   "top_group": "amazon",
   "top_group_share": 0.1635,
   "group_spend": {
    "amazon": 1820000,
    "alphabet": 1540000,
    "microsoft": 1490000,
    "salesforce": 1320000,
    "twilio": 1030000,
    "ibm": 930000,
    "datadog": 820000,
    "broadcom": 760000,
    "cisco": 640000,
    "hpe": 480000,
    "silverlake": 300000
   },
   "seconds": 412.1,
   "usage": {
    "search_calls": {
     "lite": 0,
     "standard": 0
    },
    "agent_runs": {
     "high": 4
    },
    "cache_hits": 4
   },
   "cost_usd": 2.0,
   "cost_per_correct_usd": 0.1,
   "label": "Agent for everything"
  },
  "C": {
   "correct": 20,
   "incorrect": 0,
   "missed": 0,
   "n": 20,
   "accuracy": 1.0,
   "human_review": 0,
   "groups": 11,
   "top_group": "amazon",
   "top_group_share": 0.1635,
   "group_spend": {
    "amazon": 1820000,
    "alphabet": 1540000,
    "microsoft": 1490000,
    "salesforce": 1320000,
    "twilio": 1030000,
    "ibm": 930000,
    "datadog": 820000,
    "broadcom": 760000,
    "cisco": 640000,
    "hpe": 480000,
    "silverlake": 300000
   },
   "seconds": 347.2,
   "usage": {
    "search_calls": {
     "lite": 20,
     "standard": 0
    },
    "agent_runs": {
     "high": 2
    },
    "cache_hits": 22
   },
   "cost_usd": 1.022,
   "cost_per_correct_usd": 0.0511,
   "label": "Selective verification",
   "escalated": [
    "P01",
    "P02",
    "P03",
    "P06",
    "P09",
    "P16",
    "P17",
    "P18",
    "P19",
    "P20"
   ]
  }
 },
 "payees": [
  {
   "id": "P01",
   "name": "Amazon Web Services",
   "category": "Cloud hosting",
   "spend": 1300000,
   "truth": "amazon",
   "since": 2006,
   "A": {
    "payee": "Amazon Web Services",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": []
   },
   "B": {
    "payee": "Amazon Web Services",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1018724/000101872425000004/amzn-20241231.htm"
    ]
   },
   "C": {
    "payee": "Amazon Web Services",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://aws.amazon.com/about-aws/"
    ]
   }
  },
  {
   "id": "P02",
   "name": "Whole Foods Market",
   "category": "Office catering",
   "spend": 380000,
   "truth": "amazon",
   "since": 2017,
   "A": {
    "payee": "Whole Foods Market",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://www.whobrands.com/brands/whole-foods"
    ]
   },
   "B": {
    "payee": "Whole Foods Market",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1018724/000101872417000143/amzn-201711138ka.htm"
    ]
   },
   "C": {
    "payee": "Whole Foods Market",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1018724/000101872417000143/amzn-201711138ka.htm"
    ]
   }
  },
  {
   "id": "P03",
   "name": "Twitch Interactive",
   "category": "Developer-event streaming",
   "spend": 140000,
   "truth": "amazon",
   "since": 2014,
   "A": {
    "payee": "Twitch Interactive",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://www.polaris7.io/who-owns/twitch"
    ]
   },
   "B": {
    "payee": "Twitch Interactive",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1018724/000101872416000172/amzn-20151231x10k.htm"
    ]
   },
   "C": {
    "payee": "Twitch Interactive",
    "predicted": "amazon",
    "truth": "amazon",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1018724/000101872416000172/amzn-20151231x10k.htm"
    ]
   }
  },
  {
   "id": "P04",
   "name": "LinkedIn Corporation",
   "category": "Recruiting",
   "spend": 680000,
   "truth": "microsoft",
   "since": 2016,
   "A": {
    "payee": "LinkedIn Corporation",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/LinkedIn",
     "https://www.whobrands.com/brands/linkedin"
    ]
   },
   "B": {
    "payee": "LinkedIn Corporation",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/789019/000119312516788575/d259484d8k.htm"
    ]
   },
   "C": {
    "payee": "LinkedIn Corporation",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/LinkedIn",
     "https://www.whobrands.com/brands/linkedin"
    ]
   }
  },
  {
   "id": "P05",
   "name": "GitHub",
   "category": "Developer tools",
   "spend": 560000,
   "truth": "microsoft",
   "since": 2018,
   "A": {
    "payee": "GitHub",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://whoistheownerof.com/who-owns-github-complete-story-2026/",
     "https://brandtree.org/brand/github"
    ]
   },
   "B": {
    "payee": "GitHub",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://blogs.microsoft.com/blog/2018/10/26/microsoft-completes-github-acquisition/"
    ]
   },
   "C": {
    "payee": "GitHub",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://whoistheownerof.com/who-owns-github-complete-story-2026/",
     "https://brandtree.org/brand/github"
    ]
   }
  },
  {
   "id": "P06",
   "name": "Nuance Communications",
   "category": "Speech recognition",
   "spend": 250000,
   "truth": "microsoft",
   "since": 2022,
   "A": {
    "payee": "Nuance Communications",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://www.sri.com/press/press-release/sri-international-spinoff-nuance-communications-acquired-by-microsoft-for-19-7-billion/"
    ]
   },
   "B": {
    "payee": "Nuance Communications",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://news.microsoft.com/source/2022/03/04/microsoft-completes-acquisition-of-nuance-ushering-in-new-era-of-outcomes-based-ai/"
    ]
   },
   "C": {
    "payee": "Nuance Communications",
    "predicted": "microsoft",
    "truth": "microsoft",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://news.microsoft.com/source/2022/03/04/microsoft-completes-acquisition-of-nuance-ushering-in-new-era-of-outcomes-based-ai/"
    ]
   }
  },
  {
   "id": "P07",
   "name": "Slack Technologies",
   "category": "Collaboration",
   "spend": 420000,
   "truth": "salesforce",
   "since": 2021,
   "A": {
    "payee": "Slack Technologies",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Slack_(software)",
     "https://slack.com/blog/news/salesforce-completes-acquisition-of-slack"
    ]
   },
   "B": {
    "payee": "Slack Technologies",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.salesforce.com/news/press-releases/2021/07/21/salesforce-slack-deal-close/"
    ]
   },
   "C": {
    "payee": "Slack Technologies",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Slack_(software)",
     "https://slack.com/blog/news/salesforce-completes-acquisition-of-slack"
    ]
   }
  },
  {
   "id": "P08",
   "name": "Tableau Software",
   "category": "BI",
   "spend": 380000,
   "truth": "salesforce",
   "since": 2019,
   "A": {
    "payee": "Tableau Software",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://brandtree.org/brand/tableau",
     "https://www.whobrands.com/brands/tableau"
    ]
   },
   "B": {
    "payee": "Tableau Software",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://investor.salesforce.com/news/news-details/2019/Salesforce-Completes-Acquisition-of-Tableau/default.aspx"
    ]
   },
   "C": {
    "payee": "Tableau Software",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://brandtree.org/brand/tableau",
     "https://www.whobrands.com/brands/tableau"
    ]
   }
  },
  {
   "id": "P09",
   "name": "Informatica",
   "category": "Data integration",
   "spend": 520000,
   "truth": "salesforce",
   "since": 2025,
   "A": {
    "payee": "Informatica",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://brandtree.org/brand/informatica"
    ]
   },
   "B": {
    "payee": "Informatica",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://investor.salesforce.com/news/news-details/2025/Salesforce-Completes-Acquisition-of-Informatica/default.aspx"
    ]
   },
   "C": {
    "payee": "Informatica",
    "predicted": "salesforce",
    "truth": "salesforce",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://investor.salesforce.com/news/news-details/2025/Salesforce-Completes-Acquisition-of-Informatica/default.aspx"
    ]
   }
  },
  {
   "id": "P10",
   "name": "Red Hat",
   "category": "Linux support",
   "spend": 520000,
   "truth": "ibm",
   "since": 2019,
   "A": {
    "payee": "Red Hat",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Red_Hat",
     "https://www.redhat.com/en/ibm"
    ]
   },
   "B": {
    "payee": "Red Hat",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.redhat.com/en/about/press-releases/ibm-closes-landmark-acquisition-red-hat-34-billion-defines-open-hybrid-cloud-future"
    ]
   },
   "C": {
    "payee": "Red Hat",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Red_Hat",
     "https://www.redhat.com/en/ibm"
    ]
   }
  },
  {
   "id": "P11",
   "name": "HashiCorp",
   "category": "Infrastructure tooling",
   "spend": 410000,
   "truth": "ibm",
   "since": 2025,
   "A": {
    "payee": "HashiCorp",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/HashiCorp",
     "https://www.polaris7.io/who-owns/hashicorp-inc"
    ]
   },
   "B": {
    "payee": "HashiCorp",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://newsroom.ibm.com/2025-02-27-ibm-completes-acquisition-of-hashicorp,-creates-comprehensive,-end-to-end-hybrid-cloud-platform"
    ]
   },
   "C": {
    "payee": "HashiCorp",
    "predicted": "ibm",
    "truth": "ibm",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/HashiCorp",
     "https://www.polaris7.io/who-owns/hashicorp-inc"
    ]
   }
  },
  {
   "id": "P12",
   "name": "VMware",
   "category": "Virtualisation",
   "spend": 760000,
   "truth": "broadcom",
   "since": 2023,
   "A": {
    "payee": "VMware",
    "predicted": "broadcom",
    "truth": "broadcom",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/VMware",
     "https://brandtree.org/brand/vmware"
    ]
   },
   "B": {
    "payee": "VMware",
    "predicted": "broadcom",
    "truth": "broadcom",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://investors.broadcom.com/news-releases/news-release-details/broadcom-completes-acquisition-vmware"
    ]
   },
   "C": {
    "payee": "VMware",
    "predicted": "broadcom",
    "truth": "broadcom",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/VMware",
     "https://brandtree.org/brand/vmware"
    ]
   }
  },
  {
   "id": "P13",
   "name": "Splunk",
   "category": "Log analytics",
   "spend": 640000,
   "truth": "cisco",
   "since": 2024,
   "A": {
    "payee": "Splunk",
    "predicted": "cisco",
    "truth": "cisco",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Splunk",
     "https://www.whobrands.com/brands/splunk"
    ]
   },
   "B": {
    "payee": "Splunk",
    "predicted": "cisco",
    "truth": "cisco",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://newsroom.cisco.com/c/r/newsroom/en/us/a/y2024/m03/cisco-completes-acquisition-of-splunk.html"
    ]
   },
   "C": {
    "payee": "Splunk",
    "predicted": "cisco",
    "truth": "cisco",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Splunk",
     "https://www.whobrands.com/brands/splunk"
    ]
   }
  },
  {
   "id": "P14",
   "name": "Juniper Networks",
   "category": "Network hardware",
   "spend": 480000,
   "truth": "hpe",
   "since": 2025,
   "A": {
    "payee": "Juniper Networks",
    "predicted": "hpe",
    "truth": "hpe",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://www.whobrands.com/brands/juniper",
     "https://mergr.com/company/juniper-networks/ownership"
    ]
   },
   "B": {
    "payee": "Juniper Networks",
    "predicted": "hpe",
    "truth": "hpe",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.hpe.com/us/en/newsroom/press-release/2025/07/hewlett-packard-enterprise-closes-acquisition-of-juniper-networks-to-offer-industry-leading-comprehensive-cloud-native-ai-driven-portfolio.html"
    ]
   },
   "C": {
    "payee": "Juniper Networks",
    "predicted": "hpe",
    "truth": "hpe",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://www.whobrands.com/brands/juniper",
     "https://mergr.com/company/juniper-networks/ownership"
    ]
   }
  },
  {
   "id": "P15",
   "name": "Google Cloud",
   "category": "Cloud hosting",
   "spend": 1150000,
   "truth": "alphabet",
   "since": 2008,
   "A": {
    "payee": "Google Cloud",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://brandtree.org/brand/google-cloud",
     "https://www.whobrands.com/brands/google-cloud"
    ]
   },
   "B": {
    "payee": "Google Cloud",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://abc.xyz/investor/faqs-and-general-information/"
    ]
   },
   "C": {
    "payee": "Google Cloud",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://brandtree.org/brand/google-cloud",
     "https://www.whobrands.com/brands/google-cloud"
    ]
   }
  },
  {
   "id": "P16",
   "name": "Mandiant",
   "category": "Security services",
   "spend": 390000,
   "truth": "alphabet",
   "since": 2022,
   "A": {
    "payee": "Mandiant",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": [
     "https://en.wikipedia.org/wiki/Mandiant"
    ]
   },
   "B": {
    "payee": "Mandiant",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.googlecloudpresscorner.com/2022-09-12-Google-Completes-Acquisition-of-Mandiant"
    ]
   },
   "C": {
    "payee": "Mandiant",
    "predicted": "alphabet",
    "truth": "alphabet",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.googlecloudpresscorner.com/2022-09-12-Google-Completes-Acquisition-of-Mandiant"
    ]
   }
  },
  {
   "id": "P17",
   "name": "Twilio",
   "category": "Messaging",
   "spend": 580000,
   "truth": "twilio",
   "since": null,
   "A": {
    "payee": "Twilio",
    "predicted": "twilio",
    "truth": "twilio",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": []
   },
   "B": {
    "payee": "Twilio",
    "predicted": "twilio",
    "truth": "twilio",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1447669/000144766926000021/twlo-20251231.htm"
    ]
   },
   "C": {
    "payee": "Twilio",
    "predicted": "twilio",
    "truth": "twilio",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1447669/000144766926000021/twlo-20251231.htm"
    ]
   }
  },
  {
   "id": "P18",
   "name": "Segment",
   "category": "Customer data",
   "spend": 450000,
   "truth": "twilio",
   "since": 2020,
   "A": {
    "payee": "Segment",
    "predicted": "segment",
    "truth": "twilio",
    "verdict": "missed",
    "source": "search",
    "needs_review": false,
    "urls": []
   },
   "B": {
    "payee": "Segment",
    "predicted": "twilio",
    "truth": "twilio",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.twilio.com/en-us/press/releases/twilio-completes-acquisition-segment-market-leading-customer-data-platform"
    ]
   },
   "C": {
    "payee": "Segment",
    "predicted": "twilio",
    "truth": "twilio",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.twilio.com/en-us/press/releases/twilio-completes-acquisition-segment-market-leading-customer-data-platform"
    ]
   }
  },
  {
   "id": "P19",
   "name": "Qualtrics",
   "category": "Survey software",
   "spend": 300000,
   "truth": "silverlake",
   "since": 2023,
   "A": {
    "payee": "Qualtrics",
    "predicted": "qualtrics",
    "truth": "silverlake",
    "verdict": "missed",
    "source": "search",
    "needs_review": false,
    "urls": []
   },
   "B": {
    "payee": "Qualtrics",
    "predicted": "silverlake",
    "truth": "silverlake",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.cppinvestments.com/newsroom/silver-lake-and-cpp-investments-complete-acquisition-of-qualtrics/"
    ]
   },
   "C": {
    "payee": "Qualtrics",
    "predicted": "silverlake",
    "truth": "silverlake",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.cppinvestments.com/newsroom/silver-lake-and-cpp-investments-complete-acquisition-of-qualtrics/"
    ]
   }
  },
  {
   "id": "P20",
   "name": "Datadog",
   "category": "Observability",
   "spend": 820000,
   "truth": "datadog",
   "since": null,
   "A": {
    "payee": "Datadog",
    "predicted": "datadog",
    "truth": "datadog",
    "verdict": "correct",
    "source": "search",
    "needs_review": false,
    "urls": []
   },
   "B": {
    "payee": "Datadog",
    "predicted": "datadog",
    "truth": "datadog",
    "verdict": "correct",
    "source": "agent:all",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm"
    ]
   },
   "C": {
    "payee": "Datadog",
    "predicted": "datadog",
    "truth": "datadog",
    "verdict": "correct",
    "source": "agent:escalated",
    "needs_review": false,
    "urls": [
     "https://www.sec.gov/Archives/edgar/data/1561550/000162828026008819/ddog-20251231.htm"
    ]
   }
  }
 ]
};
