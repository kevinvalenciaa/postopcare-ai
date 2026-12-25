import sys
from types import SimpleNamespace

import pytest

from ingestion import pubmed_scraper

ARTICLE_XML = """
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID>12345678</PMID>
      <Article>
        <ArticleTitle>Walking after surgery</ArticleTitle>
        <Abstract><AbstractText>Invented abstract wording.</AbstractText></Abstract>
        <AuthorList><Author><LastName>Smith</LastName><Initials>J</Initials></Author></AuthorList>
        <Journal><Title>Invented Journal</Title></Journal>
      </Article>
    </MedlineCitation>
  </PubmedArticle>
</PubmedArticleSet>
"""


@pytest.fixture
def searches(monkeypatch):
    """Answer PubMed requests locally and record each search term."""
    terms = []

    def fake_get(url, params):
        if url.endswith("/esearch.fcgi"):
            terms.append(params["term"])
        return SimpleNamespace(
            text=ARTICLE_XML,
            json=lambda: {"esearchresult": {"idlist": ["12345678"]}},
            raise_for_status=lambda: None,
        )

    monkeypatch.setattr(pubmed_scraper.requests, "get", fake_get)
    return terms


@pytest.fixture
def hip_command(searches, monkeypatch, tmp_path):
    """Set up the command for hip replacement in an empty folder."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["pubmed_scraper", "--procedure", "total-hip-replacement"])


def test_searches_for_the_requested_procedure(hip_command, searches):
    pubmed_scraper.main()
    assert searches == ["total hip replacement post operative care"]


def test_prints_a_link_to_each_paper(hip_command, capsys):
    pubmed_scraper.main()
    assert "https://pubmed.ncbi.nlm.nih.gov/12345678/" in capsys.readouterr().out


def test_saves_no_files(hip_command, tmp_path):
    pubmed_scraper.main()
    assert list(tmp_path.iterdir()) == []


def test_leaves_out_the_abstract(searches):
    assert "Invented abstract wording." not in str(pubmed_scraper.fetch_article_details(["12345678"]))
