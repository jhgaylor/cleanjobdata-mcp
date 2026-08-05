import os
from typing import Any, Dict, List, Optional

import requests
from mcp.server import MCPServer

__version__ = "0.1.1"

mcp = MCPServer("CleanJobData", version=__version__)

CLEANJOBDATA_API_BASE = "https://api.cleanjobdata.com"
REQUEST_TIMEOUT_SECONDS = 30


def get_cleanjobdata_headers() -> Dict[str, str]:
    """Get headers for CleanJobData API requests."""
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("CLEANJOBDATA_API_KEY")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _csv(values: List[Any]) -> str:
    return ",".join(str(v) for v in values)


def _bool_str(value: bool) -> str:
    # The API matches the exact strings "true"/"false", not Python's "True"/"False"
    return "true" if value else "false"


def _error_payload(e: requests.exceptions.RequestException) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"error": str(e)}
    response = getattr(e, "response", None)
    if response is not None and response.text:
        payload["detail"] = response.text
    return payload


def build_job_search_params(
    title: Optional[str] = None,
    sort_by: Optional[str] = None,
    city_id: Optional[List[int]] = None,
    state_id: Optional[List[int]] = None,
    country_id: Optional[List[int]] = None,
    location: Optional[List[str]] = None,
    remote: Optional[bool] = None,
    remote_type: Optional[str] = None,
    company_name: Optional[str] = None,
    employer_id: Optional[List[str]] = None,
    salary_min: Optional[int] = None,
    salary_max: Optional[int] = None,
    require_salary: Optional[bool] = None,
    experience_level: Optional[List[str]] = None,
    employment_type: Optional[List[str]] = None,
    published_after: Optional[str] = None,
    max_age: Optional[str] = None,
    include_expired: Optional[bool] = None,
    include_description: Optional[bool] = None,
    limit: Optional[int] = None,
    cursor: Optional[str] = None,
    count: Optional[bool] = None,
) -> Dict[str, Any]:
    """Convert search_jobs arguments into CleanJobData /jobs query parameters."""
    params: Dict[str, Any] = {}
    if title:
        params["title"] = title
    if sort_by:
        params["sort_by"] = sort_by
    if city_id:
        params["city_id"] = _csv(city_id)
    if state_id:
        params["state_id"] = _csv(state_id)
    if country_id:
        params["country_id"] = _csv(country_id)
    if location:
        params["location"] = _csv(location)
    if remote is not None:
        params["remote"] = _bool_str(remote)
    if remote_type:
        params["remote_type"] = remote_type
    if company_name:
        params["company_name"] = company_name
    if employer_id:
        params["employer_id"] = _csv(employer_id)
    if salary_min is not None and salary_max is not None:
        params["salary"] = f"{salary_min},{salary_max}"
    elif salary_min is not None:
        params["salary"] = str(salary_min)
    elif salary_max is not None:
        params["salary"] = f"0,{salary_max}"
    if require_salary is not None:
        params["require_salary"] = _bool_str(require_salary)
    if experience_level:
        params["experience_level"] = _csv(experience_level)
    if employment_type:
        params["employment_type"] = _csv(employment_type)
    if published_after:
        params["published_after"] = published_after
    if max_age:
        params["max_age"] = max_age
    if include_expired is not None:
        params["include_expired"] = _bool_str(include_expired)
    if include_description:
        params["extra_fields"] = "description"
    if limit is not None:
        params["limit"] = limit
    if cursor:
        params["cursor"] = cursor
    if count is not None:
        params["count"] = _bool_str(count)
    return params


def _search_jobs_logic(**kwargs) -> Dict[str, Any]:
    """Internal logic for searching jobs via the CleanJobData API."""
    try:
        params = build_job_search_params(**kwargs)
        response = requests.get(
            f"{CLEANJOBDATA_API_BASE}/jobs",
            headers=get_cleanjobdata_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
            params=params,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return _error_payload(e)
    except TypeError as e:
        return {"error": f"Invalid search parameter: {e}"}


@mcp.tool()
def search_jobs(
    title: Optional[str] = None,
    sort_by: Optional[str] = None,
    city_id: Optional[List[int]] = None,
    state_id: Optional[List[int]] = None,
    country_id: Optional[List[int]] = None,
    location: Optional[List[str]] = None,
    remote: Optional[bool] = None,
    remote_type: Optional[str] = None,
    company_name: Optional[str] = None,
    employer_id: Optional[List[str]] = None,
    salary_min: Optional[int] = None,
    salary_max: Optional[int] = None,
    require_salary: Optional[bool] = None,
    experience_level: Optional[List[str]] = None,
    employment_type: Optional[List[str]] = None,
    published_after: Optional[str] = None,
    max_age: Optional[str] = None,
    include_expired: Optional[bool] = None,
    include_description: Optional[bool] = None,
    limit: Optional[int] = 20,
    cursor: Optional[str] = None,
    count: Optional[bool] = None,
) -> Dict[str, Any]:
    """Search for jobs using the CleanJobData API

    Results are paginated with opaque cursors: pass the response's
    pagination.next_page (or prev_page) token back as `cursor` to move
    through pages.

    Args:
        title: Full-text search on job title / keywords
        sort_by: Sort order: "published" (default) or "relevance" (requires title)
        city_id: City IDs to filter by (use suggest_locations to find IDs)
        state_id: State IDs to filter by (use suggest_locations to find IDs)
        country_id: Country IDs to filter by (use suggest_locations to find IDs)
        location: ISO 3166-1 alpha-2 country codes (e.g. ["US", "DE"]); used
            when no city/state/country IDs are provided
        remote: True to return remote-only jobs
        remote_type: One of fully_remote, remote_country, remote_region, hybrid
        company_name: Substring match on company name
        employer_id: Company IDs to filter by (max 100)
        salary_min: Minimum salary for the salary range filter
        salary_max: Maximum salary for the salary range filter
        require_salary: True to only return jobs with a verified salary
        experience_level: Experience levels: EN (entry), MI (mid), SE (senior), EX (executive)
        employment_type: Employment types: FULL_TIME, PART_TIME, CONTRACT, INTERN,
            TEMPORARY, FREELANCE, APPRENTICESHIP, VOLUNTEER, PER_DIEM, OTHER
        published_after: Only jobs published at or after this ISO 8601 instant
        max_age: Rolling window on published date, integer with optional unit h/d/w (e.g. "7d")
        include_expired: True to also include closed/expired listings
        include_description: True to include the full HTML job description
            (excluded from list results by default)
        limit: Results per request (1-100)
        cursor: Opaque pagination token from a previous response
        count: True to include the total job count in pagination (costs an extra query)
    """
    args = locals()
    return _search_jobs_logic(**args)


def _get_job_logic(job_id: int) -> Dict[str, Any]:
    """Internal logic for retrieving a specific job via the CleanJobData API."""
    try:
        response = requests.get(
            f"{CLEANJOBDATA_API_BASE}/jobs/{job_id}",
            headers=get_cleanjobdata_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return _error_payload(e)


@mcp.tool()
def get_job(job_id: int) -> Dict[str, Any]:
    """Get detailed information about a specific job, including its full description

    Args:
        job_id: The unique numeric identifier of the job
    """
    return _get_job_logic(job_id=job_id)


def _search_companies_logic(
    query: Optional[str] = None,
    website_url: Optional[str] = None,
    employer_id: Optional[List[str]] = None,
    active: Optional[bool] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> Dict[str, Any]:
    """Internal logic for searching companies via the CleanJobData API."""
    try:
        params: Dict[str, Any] = {}
        if employer_id:
            params["employer_id"] = _csv(employer_id)
        if website_url:
            params["website_url"] = website_url
        if query:
            params["q"] = query
        if active is not None:
            params["active"] = _bool_str(active)
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        response = requests.get(
            f"{CLEANJOBDATA_API_BASE}/companies",
            headers=get_cleanjobdata_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
            params=params,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return _error_payload(e)


@mcp.tool()
def search_companies(
    query: Optional[str] = None,
    website_url: Optional[str] = None,
    employer_id: Optional[List[str]] = None,
    active: Optional[bool] = None,
    limit: Optional[int] = 20,
    offset: Optional[int] = None,
) -> Dict[str, Any]:
    """Search for companies using the CleanJobData API

    query, website_url, and employer_id are mutually exclusive lookup modes,
    checked in priority order: employer_id, then website_url, then query.

    Args:
        query: Company name to search for (fuzzy match, ranked by relevance)
        website_url: Match by registrable domain; accepts a bare domain or full URL
        employer_id: Look up one or more companies directly by ID (max 100)
        active: Only return companies with active jobs (default true)
        limit: Results per request (max 100 when searching)
        offset: Skip this many rows
    """
    return _search_companies_logic(
        query=query,
        website_url=website_url,
        employer_id=employer_id,
        active=active,
        limit=limit,
        offset=offset,
    )


def _get_company_logic(company_id: str) -> Dict[str, Any]:
    """Internal logic for retrieving a specific company via the CleanJobData API."""
    try:
        response = requests.get(
            f"{CLEANJOBDATA_API_BASE}/companies/{company_id}",
            headers=get_cleanjobdata_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return _error_payload(e)


@mcp.tool()
def get_company(company_id: str) -> Dict[str, Any]:
    """Get detailed information about a specific company, including enrichment data

    Args:
        company_id: The unique identifier of the company (employer_id)
    """
    return _get_company_logic(company_id=company_id)


def _suggest_locations_logic(
    query: str,
    kinds: Optional[List[str]] = None,
    limit: Optional[int] = None,
) -> Any:
    """Internal logic for geo autocomplete via the CleanJobData API."""
    try:
        params: Dict[str, Any] = {"q": query}
        if kinds:
            params["kinds"] = _csv(kinds)
        if limit is not None:
            params["limit"] = limit
        response = requests.get(
            f"{CLEANJOBDATA_API_BASE}/geo/suggest",
            headers=get_cleanjobdata_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
            params=params,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return _error_payload(e)


@mcp.tool()
def suggest_locations(
    query: str,
    kinds: Optional[List[str]] = None,
    limit: Optional[int] = 10,
) -> Any:
    """Look up city/state/country IDs by name for use in search_jobs filters

    Args:
        query: The search query (e.g. a city, state, or country name)
        kinds: Location types to include: city, state, country (default all)
        limit: Maximum results to return (1-30)
    """
    return _suggest_locations_logic(query=query, kinds=kinds, limit=limit)


@mcp.prompt()
def create_candidate_profile(
    name: str,
    linkedin_url: Optional[str] = None,
    personal_website: Optional[str] = None,
    resume_text: Optional[str] = None,
) -> str:
    """Create a prompt to help search for jobs based on candidate profile

    Args:
        name: The candidate's name
        linkedin_url: URL to candidate's LinkedIn profile
        personal_website: URL to candidate's personal website/portfolio
        resume_text: Text content from candidate's resume
    """
    prompt_parts = [
        f"I am {name}, a job seeker looking for relevant opportunities.",
    ]

    if linkedin_url:
        prompt_parts.append(f"My LinkedIn profile is available at: {linkedin_url}")

    if personal_website:
        prompt_parts.append(f"My personal website/portfolio is: {personal_website}")

    if resume_text:
        prompt_parts.append("\nHere is my resume content:")
        prompt_parts.append(resume_text)

    prompt_parts.append("\nBased on my profile above, please:")
    prompt_parts.extend(
        [
            "1. Identify key skills, experience level, and job preferences",
            "2. Suggest relevant job titles and keywords for searching",
            "3. Recommend search parameters (location, salary range, remote preference, etc.)",
            "4. Create targeted search queries using the CleanJobData API tools",
        ]
    )

    return "\n".join(prompt_parts)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
