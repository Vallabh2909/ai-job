"""
Job scraping utilities — extracted from job_finder.py for use by the API.
"""
import time
import random
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def search_linkedin_jobs(keywords: str, location: str, page_number: int = 0) -> list:
    """Search LinkedIn public job listings. Returns a list of job dicts."""
    start = page_number * 25
    params = {
        "keywords": keywords,
        "location": location,
        "start": str(start),
        "position": "1",
        "pageNum": str(page_number),
    }
    url = "https://www.linkedin.com/jobs/search/"

    time.sleep(random.uniform(1.5, 3.0))

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as e:
        return [{"error": str(e)}]

    soup = BeautifulSoup(resp.text, "html.parser")
    jobs = []

    cards = soup.select(
        "div.base-card, "
        "li.jobs-search-results__list-item, "
        "div.job-search-card"
    )

    for card in cards:
        job = {}

        title_el = card.select_one(
            "h3.base-search-card__title, "
            "h3.job-search-card__title, "
            "a.base-card__full-link"
        )
        if title_el:
            job["title"] = title_el.get_text(strip=True)

        company_el = card.select_one(
            "h4.base-search-card__subtitle, a.hidden-nested-link"
        )
        if company_el:
            job["company"] = company_el.get_text(strip=True)

        loc_el = card.select_one("span.job-search-card__location")
        if loc_el:
            job["location"] = loc_el.get_text(strip=True)

        link_el = card.select_one("a.base-card__full-link, a[href*='/jobs/view/']")
        if link_el and link_el.get("href"):
            raw_url = link_el["href"].split("?")[0].strip()
            if raw_url.startswith("//"):
                raw_url = "https:" + raw_url
            elif not raw_url.startswith("http"):
                raw_url = "https://www.linkedin.com" + raw_url
            job["job_url"] = raw_url

        date_el = card.select_one("time, span.job-search-card__listdate")
        if date_el:
            job["posted"] = date_el.get_text(strip=True)

        if job.get("title") and job.get("job_url"):
            jobs.append(job)

    return jobs


def get_job_details(job_url: str) -> dict:
    """Scrape full job description from a LinkedIn job posting."""
    time.sleep(random.uniform(1.0, 2.5))

    try:
        resp = requests.get(job_url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as e:
        return {"error": str(e), "url": job_url}

    soup = BeautifulSoup(resp.text, "html.parser")
    result = {"url": job_url}

    title_el = soup.select_one(
        "h1.top-card-layout__title, h2.top-card-layout__title, h1.topcard__title"
    )
    if title_el:
        result["title"] = title_el.get_text(strip=True)

    company_el = soup.select_one(
        "a.topcard__org-name-link, span.topcard__flavor, "
        "a[data-tracking-control-name*='topcard']"
    )
    if company_el:
        result["company"] = company_el.get_text(strip=True)

    loc_el = soup.select_one(
        "span.topcard__flavor--bullet, span.top-card-layout__bullet"
    )
    if loc_el:
        result["location"] = loc_el.get_text(strip=True)

    desc_el = soup.select_one(
        "div.description__text, div.show-more-less-html__markup, "
        "section.description div.core-section-container__content"
    )
    if desc_el:
        desc_text = desc_el.get_text(separator="\n", strip=True)
        if len(desc_text) > 3000:
            desc_text = desc_text[:3000] + "\n... [truncated]"
        result["description"] = desc_text
    else:
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc and meta_desc.get("content"):
            result["description"] = meta_desc["content"]

    criteria_items = soup.select("li.description__job-criteria-item")
    for item in criteria_items:
        label_el = item.select_one("h3")
        value_el = item.select_one("span")
        if label_el and value_el:
            label = label_el.get_text(strip=True).lower()
            value = value_el.get_text(strip=True)
            if "seniority" in label:
                result["seniority_level"] = value
            elif "employment" in label:
                result["employment_type"] = value
            elif "function" in label:
                result["job_function"] = value
            elif "industr" in label:
                result["industries"] = value

    return result


def parse_resume_text(file_path: str) -> str:
    """Extract text from a PDF resume."""
    import pdfplumber
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)
