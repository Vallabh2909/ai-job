"""
Job Finder Agent — Scrapes public LinkedIn jobs & matches them to your resume.
No login required. Uses smolagents CodeAgent with Groq/LiteLLM.

Usage:
    python job_finder.py
    python job_finder.py --keywords "Python Developer" --location "Bangalore" --pages 3
"""

import argparse
import json
import os
import re
import time
import random
from datetime import datetime

import pdfplumber
import requests
from bs4 import BeautifulSoup
from smolagents import LiteLLMModel, CodeAgent, tool
import litellm


# ─── Configuration ─────────────────────────────────────────────────────────────
RESUME_PATH = os.path.abspath("./resume.pdf")
OUTPUT_DIR = os.path.abspath("./results")
os.makedirs(OUTPUT_DIR, exist_ok=True)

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


# ─── Tools ─────────────────────────────────────────────────────────────────────

@tool
def parse_resume(file_path: str) -> str:
    """Extract all text content from a PDF resume file.

    Args:
        file_path: Absolute path to the PDF resume file.
    """
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    full_text = "\n".join(text_parts)
    if not full_text.strip():
        return "ERROR: Could not extract text from PDF. The file may be image-based."
    return full_text


@tool
def search_linkedin_jobs(keywords: str, location: str, page_number: int) -> list:
    """Search LinkedIn public job listings. Returns a list of job dicts.
    Each job dict has keys: title, company, location, job_url, posted.
    LinkedIn shows ~25 jobs per page. page_number starts at 0.

    Args:
        keywords: Job search keywords, e.g. "Software Engineer" or "Python Developer".
        location: Location to search in, e.g. "Pune" or "Bangalore, India".
        page_number: Page number to fetch (0-indexed). Each page has ~25 jobs.
    """
    start = page_number * 25
    params = {
        "keywords": keywords,
        "location": location,
        "start": str(start),
        "position": "1",
        "pageNum": str(page_number),
    }
    url = "https://www.linkedin.com/jobs/search/"

    # Polite delay to avoid rate-limiting
    time.sleep(random.uniform(1.5, 3.0))

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as e:
        return [{"error": str(e)}]

    soup = BeautifulSoup(resp.text, "html.parser")

    jobs = []
    # LinkedIn public pages use <div class="base-card"> or <li> with job card classes
    cards = soup.select(
        "div.base-card, "
        "li.jobs-search-results__list-item, "
        "div.job-search-card"
    )

    for card in cards:
        job = {}

        # Title
        title_el = card.select_one(
            "h3.base-search-card__title, "
            "h3.job-search-card__title, "
            "a.base-card__full-link"
        )
        if title_el:
            job["title"] = title_el.get_text(strip=True)

        # Company
        company_el = card.select_one(
            "h4.base-search-card__subtitle, "
            "a.hidden-nested-link"
        )
        if company_el:
            job["company"] = company_el.get_text(strip=True)

        # Location
        loc_el = card.select_one("span.job-search-card__location")
        if loc_el:
            job["location"] = loc_el.get_text(strip=True)

        # Job URL
        link_el = card.select_one("a.base-card__full-link, a[href*='/jobs/view/']")
        if link_el and link_el.get("href"):
            raw_url = link_el["href"].split("?")[0].strip()
            # Ensure it's a full URL
            if raw_url.startswith("//"):
                raw_url = "https:" + raw_url
            elif not raw_url.startswith("http"):
                raw_url = "https://www.linkedin.com" + raw_url
            job["job_url"] = raw_url

        # Metadata (posted date, etc.)
        date_el = card.select_one("time, span.job-search-card__listdate")
        if date_el:
            job["posted"] = date_el.get_text(strip=True)

        # Only include cards that have at least title + URL
        if job.get("title") and job.get("job_url"):
            jobs.append(job)

    return jobs


@tool
def get_job_details(job_url: str) -> dict:
    """Scrape the full job description from a public LinkedIn job posting page.
    Returns a dict with keys: url, title, company, location, description,
    seniority_level, employment_type, job_function, industries.

    Args:
        job_url: Full URL to a LinkedIn job posting, e.g. https://in.linkedin.com/jobs/view/...
    """
    # Polite delay
    time.sleep(random.uniform(1.0, 2.5))

    try:
        resp = requests.get(job_url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as e:
        return {"error": str(e), "url": job_url}

    soup = BeautifulSoup(resp.text, "html.parser")

    result = {"url": job_url}

    # Title
    title_el = soup.select_one(
        "h1.top-card-layout__title, "
        "h2.top-card-layout__title, "
        "h1.topcard__title"
    )
    if title_el:
        result["title"] = title_el.get_text(strip=True)

    # Company
    company_el = soup.select_one(
        "a.topcard__org-name-link, "
        "span.topcard__flavor, "
        "a[data-tracking-control-name*='topcard']"
    )
    if company_el:
        result["company"] = company_el.get_text(strip=True)

    # Location
    loc_el = soup.select_one(
        "span.topcard__flavor--bullet, "
        "span.top-card-layout__bullet"
    )
    if loc_el:
        result["location"] = loc_el.get_text(strip=True)

    # Full job description
    desc_el = soup.select_one(
        "div.description__text, "
        "div.show-more-less-html__markup, "
        "section.description div.core-section-container__content"
    )
    if desc_el:
        desc_text = desc_el.get_text(separator="\n", strip=True)
        # Truncate very long descriptions to save tokens
        if len(desc_text) > 3000:
            desc_text = desc_text[:3000] + "\n... [truncated]"
        result["description"] = desc_text
    else:
        # Fallback: try to get from meta tag
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc and meta_desc.get("content"):
            result["description"] = meta_desc["content"]

    # Job criteria (seniority, employment type, etc.)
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


@tool
def save_results(results: dict, filename: str) -> str:
    """Save job results data to a JSON file in the results directory.

    Args:
        results: A dictionary containing the job results to save, with keys like
                 candidate_summary, search_keywords, matched_jobs, etc.
        filename: Name for the output file (without extension), e.g. "matched_jobs".
    """
    output_path = os.path.join(OUTPUT_DIR, f"{filename}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    return f"Results saved to: {output_path}"


# ─── Model Setup ───────────────────────────────────────────────────────────────
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing GROQ_API_KEY in environment.")

model = LiteLLMModel(
    "groq/meta-llama/llama-4-scout-17b-16e-instruct",
    api_base="https://api.groq.com/openai/v1",
    api_key=api_key,
    num_retries=4,
    timeout=90,
)
model.flatten_messages_as_text = True
litellm.num_retries = 4
litellm.retry_after = 8


# ─── Agent Setup ───────────────────────────────────────────────────────────────
agent = CodeAgent(
    tools=[parse_resume, search_linkedin_jobs, get_job_details, save_results],
    model=model,
    add_base_tools=False,
    verbosity_level=2,
    max_steps=30,
    additional_authorized_imports=["json"],  # Let agent parse JSON
)


# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="AI Job Finder Agent")
    parser.add_argument("--keywords", type=str, default=None,
                        help="Job search keywords (default: extracted from resume)")
    parser.add_argument("--location", type=str, default="Pune",
                        help="Job location to search (default: Pune)")
    parser.add_argument("--pages", type=int, default=2,
                        help="Number of search result pages to scrape (default: 2)")
    parser.add_argument("--resume", type=str, default=RESUME_PATH,
                        help="Path to resume PDF")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    task = f"""You are a Job Finder agent. Your goal is to find the best matching LinkedIn jobs for the user.

IMPORTANT: All tools return Python objects directly (lists, dicts, strings).
You can access them like normal Python variables. For example:
  jobs = search_linkedin_jobs(keywords="...", location="...", page_number=0)
  # jobs is a Python list of dicts, e.g. [{{ "title": "...", "company": "...", "job_url": "..." }}]
  for job in jobs:
      print(job["title"], job["company"])

You CAN import json if you need it.

STEP 1 — PARSE RESUME:
- Call parse_resume(file_path="{args.resume}") to get the resume text.
- Analyze it and identify: key skills, technologies, years of experience, and job title preferences.
- Print a brief candidate summary.

STEP 2 — SEARCH JOBS:
{"- Use these search keywords: " + json.dumps(args.keywords) if args.keywords else "- Based on the resume, decide the best 1-2 search keyword phrases (e.g. job titles that match the resume)."}
- Location: "{args.location}"
- Search {args.pages} page(s) (page_number 0 to {args.pages - 1}) using search_linkedin_jobs().
- The tool returns a Python list of dicts. Each dict has: title, company, location, job_url, posted.
- Collect all jobs into one list.
- Print how many jobs were found.

STEP 3 — GET JOB DETAILS:
- From the collected jobs, pick the TOP 8 most promising ones based on title/company match with the resume.
- For each, call get_job_details(job_url=job["job_url"]) to get the full description.
- The tool returns a Python dict with keys: title, company, location, description, url, etc.
- Skip jobs where description is missing or there's an error.

STEP 4 — MATCH & RANK:
- For each job that has a description, score the match (0-100) based on:
  * Skill match: How many candidate skills match the job requirements?
  * Experience level fit: Does the candidate's experience level match?
  * Role relevance: Is this the type of role the candidate is looking for?
- Assign each job a match_score and a brief match_reason.

STEP 5 — SAVE RESULTS:
- Build a Python dict with:
  * "candidate_summary": brief profile summary (string)
  * "search_keywords": what you searched for (string)
  * "search_location": "{args.location}"
  * "timestamp": "{timestamp}"
  * "matched_jobs": list of job dicts sorted by match_score (highest first), each with:
    - "title", "company", "location", "job_url", "match_score", "match_reason",
    - "key_requirements" (list of strings), "matching_skills" (list of strings)
- Call save_results(results=that_dict, filename="jobs_{timestamp}")
- Print the final ranked list nicely.

RULES:
- Do NOT import anything except json.
- Tools return Python objects — use them directly, do NOT do string parsing.
- Be efficient — don't fetch details for obviously irrelevant jobs.
- Print progress at each step.
"""

    print("=" * 60)
    print("🔍 AI Job Finder Agent")
    print("=" * 60)
    print(f"  Resume:   {args.resume}")
    print(f"  Keywords: {args.keywords or '(auto-detect from resume)'}")
    print(f"  Location: {args.location}")
    print(f"  Pages:    {args.pages}")
    print("=" * 60)

    try:
        result = agent.run(task)
        print("\n" + "=" * 60)
        print("✅ AGENT COMPLETED")
        print("=" * 60)
        print(result)
    except Exception as e:
        print(f"\n❌ Agent error: {e}")
        raise


if __name__ == "__main__":
    main()
