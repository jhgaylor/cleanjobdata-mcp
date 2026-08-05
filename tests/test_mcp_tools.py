from unittest.mock import MagicMock, patch

from requests.exceptions import HTTPError

from cleanjobdata_mcp.server import (
    CLEANJOBDATA_API_BASE,
    _get_company_logic,
    _get_job_logic,
    _search_companies_logic,
    _search_jobs_logic,
    _suggest_locations_logic,
    build_job_search_params,
    create_candidate_profile,
    get_cleanjobdata_headers,
)

BASE_URL = CLEANJOBDATA_API_BASE


def make_response(json_data, status_code=200, error=None, text=""):
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = json_data
    response.text = text
    if error:
        response.raise_for_status.side_effect = HTTPError(error, response=response)
    else:
        response.raise_for_status.return_value = None
    return response


def test_headers_without_api_key(monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    headers = get_cleanjobdata_headers()
    assert "Authorization" not in headers


def test_headers_with_api_key(monkeypatch):
    monkeypatch.setenv("CLEANJOBDATA_API_KEY", "secret123")
    headers = get_cleanjobdata_headers()
    assert headers["Authorization"] == "Bearer secret123"


def test_build_job_search_params_csv_and_booleans():
    params = build_job_search_params(
        city_id=[5391959, 5128581],
        location=["US", "DE"],
        remote=True,
        require_salary=False,
        experience_level=["MI", "SE"],
        employment_type=["FULL_TIME"],
        include_expired=False,
    )
    assert params["city_id"] == "5391959,5128581"
    assert params["location"] == "US,DE"
    assert params["remote"] == "true"
    assert params["require_salary"] == "false"
    assert params["experience_level"] == "MI,SE"
    assert params["employment_type"] == "FULL_TIME"
    assert params["include_expired"] == "false"


def test_build_job_search_params_salary_combinations():
    assert build_job_search_params(salary_min=120000, salary_max=150000)["salary"] == (
        "120000,150000"
    )
    assert build_job_search_params(salary_min=120000)["salary"] == "120000"
    assert build_job_search_params(salary_max=150000)["salary"] == "0,150000"
    assert "salary" not in build_job_search_params(title="engineer")


def test_build_job_search_params_description_flag():
    params = build_job_search_params(include_description=True)
    assert params["extra_fields"] == "description"
    assert "include_description" not in params


@patch("cleanjobdata_mcp.server.requests.get")
def test_search_jobs_success(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response(
        {
            "data": [{"id": 123456, "title": "Software Engineer"}],
            "pagination": {"limit": 20, "next_page": "abc", "prev_page": None},
            "meta": {"query_time_ms": 45, "filters_applied": []},
        }
    )

    result = _search_jobs_logic(title="Software Engineer", limit=20)

    mock_get.assert_called_once()
    call_args, call_kwargs = mock_get.call_args
    assert call_args[0] == f"{BASE_URL}/jobs"
    assert call_kwargs["params"] == {"title": "Software Engineer", "limit": 20}

    assert "error" not in result
    assert result["data"][0]["title"] == "Software Engineer"
    assert result["pagination"]["next_page"] == "abc"


@patch("cleanjobdata_mcp.server.requests.get")
def test_search_jobs_api_error(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response({}, status_code=500, error="Internal Server Error")

    result = _search_jobs_logic(title="test")

    mock_get.assert_called_once()
    assert "error" in result
    assert "Internal Server Error" in result["error"]


@patch("cleanjobdata_mcp.server.requests.get")
def test_search_jobs_error_includes_api_detail(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    body = '{"error":"Unauthorized: Missing API key"}'
    mock_get.return_value = make_response({}, status_code=401, error="Unauthorized", text=body)

    result = _search_jobs_logic(title="test")

    assert "error" in result
    assert result["detail"] == body


def test_search_jobs_invalid_parameter():
    result = _search_jobs_logic(bogus_param="nope")
    assert "error" in result
    assert "Invalid search parameter" in result["error"]


@patch("cleanjobdata_mcp.server.requests.get")
def test_get_job_success(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    job_id = 40652107
    mock_get.return_value = make_response(
        {"id": job_id, "title": "Specific Job", "description": "<p>Details...</p>"}
    )

    result = _get_job_logic(job_id=job_id)

    mock_get.assert_called_once()
    call_args, _ = mock_get.call_args
    assert call_args[0] == f"{BASE_URL}/jobs/{job_id}"

    assert "error" not in result
    assert result["id"] == job_id
    assert result["title"] == "Specific Job"


@patch("cleanjobdata_mcp.server.requests.get")
def test_get_job_not_found(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response({}, status_code=404, error="Not Found")

    result = _get_job_logic(job_id=999999999)

    mock_get.assert_called_once()
    assert "error" in result
    assert "Not Found" in result["error"]


@patch("cleanjobdata_mcp.server.requests.get")
def test_search_companies_by_name(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response(
        {
            "data": [{"id": "a1B2c3", "display_name": "Stripe"}],
            "pagination": {"limit": 20, "offset": 0, "total": 1, "has_more": False},
        }
    )

    result = _search_companies_logic(query="stripe", limit=20)

    mock_get.assert_called_once()
    call_args, call_kwargs = mock_get.call_args
    assert call_args[0] == f"{BASE_URL}/companies"
    assert call_kwargs["params"] == {"q": "stripe", "limit": 20}

    assert "error" not in result
    assert result["data"][0]["display_name"] == "Stripe"


@patch("cleanjobdata_mcp.server.requests.get")
def test_search_companies_by_employer_ids(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response({"data": []})

    _search_companies_logic(employer_id=["a1B2c3", "d4E5f6"], active=True)

    _, call_kwargs = mock_get.call_args
    assert call_kwargs["params"] == {"employer_id": "a1B2c3,d4E5f6", "active": "true"}


@patch("cleanjobdata_mcp.server.requests.get")
def test_get_company_success(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    company_id = "a1B2c3"
    mock_get.return_value = make_response(
        {"id": company_id, "display_name": "Acme Corp", "website_enrichment": {}}
    )

    result = _get_company_logic(company_id=company_id)

    mock_get.assert_called_once()
    call_args, _ = mock_get.call_args
    assert call_args[0] == f"{BASE_URL}/companies/{company_id}"

    assert "error" not in result
    assert result["display_name"] == "Acme Corp"


@patch("cleanjobdata_mcp.server.requests.get")
def test_suggest_locations_success(mock_get, monkeypatch):
    monkeypatch.delenv("CLEANJOBDATA_API_KEY", raising=False)
    mock_get.return_value = make_response(
        [
            {
                "kind": "city",
                "name": "San Francisco",
                "display_label": "San Francisco, California, United States",
                "city_id": 5391959,
            }
        ]
    )

    result = _suggest_locations_logic(query="San Francisco", kinds=["city"], limit=5)

    mock_get.assert_called_once()
    call_args, call_kwargs = mock_get.call_args
    assert call_args[0] == f"{BASE_URL}/geo/suggest"
    assert call_kwargs["params"] == {"q": "San Francisco", "kinds": "city", "limit": 5}

    assert result[0]["city_id"] == 5391959


@patch("cleanjobdata_mcp.server.requests.get")
def test_api_key_sent_as_bearer_token(mock_get, monkeypatch):
    monkeypatch.setenv("CLEANJOBDATA_API_KEY", "secret123")
    mock_get.return_value = make_response({"data": []})

    _search_jobs_logic(title="test")

    _, call_kwargs = mock_get.call_args
    assert call_kwargs["headers"]["Authorization"] == "Bearer secret123"


def test_create_candidate_profile():
    name = "Test Candidate"
    linkedin = "linkedin.com/test"
    website = "test.com"
    resume = "Experienced professional..."

    prompt = create_candidate_profile(
        name=name, linkedin_url=linkedin, personal_website=website, resume_text=resume
    )

    assert name in prompt
    assert linkedin in prompt
    assert website in prompt
    assert resume in prompt
    assert "Based on my profile above, please:" in prompt
    assert "CleanJobData API tools" in prompt
