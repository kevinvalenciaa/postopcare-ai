

# pubmed_scraper.py
"""
PubMed API Scraper for PostopCare

Lists papers for an author to read. Abstracts are left out and nothing is
saved to disk, because publishers may hold the copyright.

Usage (from src/backend):
    python -m ingestion.pubmed_scraper --procedure "knee replacement"

The surgery can have any name from the list in core/surgeries, such as "TKR". A
name that isn't on it is searched for as typed.

Setup:
    pip install requests
    Get free API key: https://www.ncbi.nlm.nih.gov/account/

PubMed API returns XML by default. Key endpoints:
    - esearch: Search and get PMIDs
    - efetch: Get full article details by PMID
"""
# make sure to install python-dotenv and requests to ensure dependencies work properly
import argparse
import requests
import xml.etree.ElementTree as ET
from typing import Optional
import os
from dotenv import load_dotenv

from core.surgeries import AskWhich, Match, NotAnOperation, find_surgery

# Load environment variables from .env file
load_dotenv()

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
API_KEY = os.getenv("PUBMED_API_KEY")


def search_pubmed(query: str, max_results: int = 10) -> list[str]:
    """
    Search PubMed and return list of PMIDs.
    
    Uses the esearch endpoint: {BASE_URL}/esearch.fcgi
    
    Input:
        query = "knee replacement post operative care"
        max_results = 10
    
    Output:
        ["39847123", "39845678", "39842345", ...]  # List of PMIDs
    
    Example API URL:
        https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=knee+replacement&retmax=10&retmode=json&api_key=YOUR_KEY
    
    Example Response (JSON mode):
        {
            "esearchresult": {
                "count": "12345",
                "retmax": "10",
                "idlist": ["39847123", "39845678", ...]
            }
        }
    """
    # TODO: Implement
    # 1. Build URL with params: db=pubmed, term=query, retmax=max_results, retmode=json
    # 2. Add api_key if available
    # 3. Make GET request
    # 4. Parse JSON response
    # 5. Return idlist
    
    # Build request parameters
    params = {
        'db': 'pubmed',
        'term': query,
        'retmax': max_results,
        'retmode': 'json'
    }
    
    #adding the api key
    if API_KEY:
        params['api_key'] = API_KEY
    
    # Make GET request to esearch endpoint
    url = f"{BASE_URL}/esearch.fcgi"
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    # Parse JSON response and return idlist
    data = response.json()
    return data['esearchresult']['idlist']





    pass


def fetch_article_details(pmids: list[str]) -> list[dict]:
    """
    Fetch citation details for given PMIDs, without the abstracts.
    
    Uses the efetch endpoint: {BASE_URL}/efetch.fcgi
    
    Input:
        pmids = ["39847123", "39845678"]
    
    Output:
        [
            {
                "pmid": "39847123",
                "title": "Post-operative care following total knee arthroplasty",
                "authors": ["Smith J", "Johnson M"],
                "journal": "Journal of Bone and Joint Surgery",
                "year": "2023"
            },
            ...
        ]
    
    Example API URL:
        https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=39847123,39845678&retmode=xml&api_key=YOUR_KEY
    
    XML Structure to Parse:
        <PubmedArticleSet>
            <PubmedArticle>
                <MedlineCitation>
                    <PMID>39847123</PMID>
                    <Article>
                        <ArticleTitle>Post-operative care...</ArticleTitle>
                        <AuthorList>
                            <Author>
                                <LastName>Smith</LastName>
                                <Initials>J</Initials>
                            </Author>
                        </AuthorList>
                        <Journal>
                            <Title>Journal of Bone and Joint Surgery</Title>
                        </Journal>
                    </Article>
                    <DateCompleted>
                        <Year>2023</Year>
                    </DateCompleted>
                </MedlineCitation>
            </PubmedArticle>
        </PubmedArticleSet>
    """
    # TODO: Implement
    # 1. Build URL with params: db=pubmed, id=comma_separated_pmids, retmode=xml
    # 2. Make GET request
    # 3. Parse XML using ET.fromstring(response.text)
    # 4. Loop through each PubmedArticle element
    # 5. Extract: PMID, ArticleTitle, Authors, Journal Title, Year
    # 6. Return list of article dicts
    
    #coma seperated list of pmids
    pmid_list = ','.join(pmids)
    
    # request parameters 
    params = {
        'db': 'pubmed',
        'id': pmid_list,
        'retmode': 'xml'
    }
    
    #add api key if it's available 
    if API_KEY:
        params['api_key'] = API_KEY
    
    #make the GET request to efetch the endpoint
    url = f"{BASE_URL}/efetch.fcgi"
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    #parse through the xml response 
    root = ET.fromstring(response.text)
    articles = []
    
    # Loop through each PubmedArticle element
    for article_elem in root.findall('.//PubmedArticle'):
        medline_citation = article_elem.find('MedlineCitation')
        if medline_citation is None:
            continue
        
        # Extract the pmid 
        pmid_elem = medline_citation.find('PMID')
        pmid = pmid_elem.text if pmid_elem is not None else ""
        
        # get article information
        article = medline_citation.find('Article')
        if article is None:
            continue
        
        # take the tile 
        title_elem = article.find('ArticleTitle')
        title = title_elem.text if title_elem is not None else ""
        
        # get author name
        authors = []
        author_list = article.find('AuthorList')
        if author_list is not None:
            for author in author_list.findall('Author'):
                last_name_elem = author.find('LastName')
                initials_elem = author.find('Initials')
                if last_name_elem is not None and initials_elem is not None:
                    authors.append(f"{last_name_elem.text} {initials_elem.text}")
                elif last_name_elem is not None:
                    authors.append(last_name_elem.text)
        
        # take journla title 
        journal_title = ""
        journal = article.find('Journal')
        if journal is not None:
            journal_title_elem = journal.find('Title')
            journal_title = journal_title_elem.text if journal_title_elem is not None else ""
        
        # take year 
        year = ""
        date_completed = medline_citation.find('DateCompleted')
        if date_completed is not None:
            year_elem = date_completed.find('Year')
            year = year_elem.text if year_elem is not None else ""
        
        #article dictionary with all the article key features
        article_dict = {
            "pmid": pmid,
            "title": title,
            "authors": authors,
            "journal": journal_title,
            "year": year
        }
        
        articles.append(article_dict)
    
    return articles


def name_for_pubmed(typed: str) -> str:
    """The medical name of a listed surgery, or the typed name of another one.

    Raises ValueError if the name could mean several operations, or none.
    """
    match find_surgery(typed):
        case Match(surgery):
            return surgery.medical_names[0]
        case AskWhich(choices):
            names = ", ".join(surgery.name for surgery in choices)
            raise ValueError(f"“{typed}” isn't clear. Try one of these: {names}.")
        case NotAnOperation(name=name):
            raise ValueError(f"{name} is not an operation.")
        case _:
            return typed.replace("-", " ")


def main() -> None:
    """Print the papers PubMed finds for one procedure."""
    parser = argparse.ArgumentParser(description="List PubMed papers about recovery from a procedure.")
    parser.add_argument("--procedure", required=True, help='for example "knee replacement" or TKR')
    try:
        procedure = name_for_pubmed(parser.parse_args().procedure)
    except ValueError as error:
        parser.error(str(error))

    pmids = search_pubmed(f"{procedure} post operative care")
    if not pmids:
        print(f"No papers found for {procedure}.")
        return

    for article in fetch_article_details(pmids):
        print(f"PMID: {article['pmid']}")
        print(f"  Title: {article['title']}")
        print(f"  Authors: {', '.join(article['authors'][:2])}")
        print(f"  Link: https://pubmed.ncbi.nlm.nih.gov/{article['pmid']}/")


if __name__ == "__main__":
    main()
