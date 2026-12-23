# API Test Portfolio

[![API tests](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml)
[![AlaAkita Gate](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml)

![Overview: two systems under test with 69 automated tests, traceability, and CI on Python 3.11 and 3.13](docs/overview_v4.png)

Automated API tests for the `/posts` resource of [JSONPlaceholder](https://jsonplaceholder.typicode.com), written with pytest and requests. Every expected value is traced to a recorded observation of the real API.

The project also contains a small meeting room booking service (`app/`, SQLite) as a second system under test. It covers business rules, data stored in the database and concurrent requests, which the demo API cannot support.

Latest test results: [status page](https://alaakita-code.github.io/api-test-portfolio/)

中文說明：[README.zh-TW.md](README.zh-TW.md)

## Purpose

This project demonstrates an evidence-based approach to designing and automating API tests:

- Test design precedes implementation. Each test maps to a case in the [test plan](docs/test_plan.md).
- Expected values are derived from evidence. For JSONPlaceholder they are taken from [recorded API responses](docs/api_observed.md); for the booking service they follow the stated booking rules.
- Assertions cover more than the status code: fields, data types, content and headers are verified.
- Known limitations are documented, not hidden.

## Test Coverage

27 tests: 26 planned test cases and 1 smoke test. These run against JSONPlaceholder.

42 further tests run against the local booking service (BKG-01 to BKG-33). Their expected values come from the stated booking rules.

| Group | Tests | What it checks |
|---|---|---|
| Positive | 11 | Valid requests return the expected status, fields, types and content; every post in the list matches a JSON Schema |
| Boundary | 6 | Ids at the edges of the valid range (1-100) and just outside it |
| Negative | 5 | Unknown paths, filters with no match, empty request bodies, unknown ids |
| Error handling | 2 | A slow or silent API causes a clear failure instead of a hang |
| Repeat requests | 2 | Sending the same request again gives the same result |
| Smoke | 1 | The environment and connection work |
| Booking API | 28 | Overlap rule, input validation, change, cancellation, simultaneous requests |
| Booking rules | 2 | 500 generated bookings and 500 changes compared with a reference model |
| Booking database | 12 | Stored rows checked with SQL, constraints, persistence |

## Architecture

Each test file reaches its system under test in one of three ways. JSONPlaceholder tests go through the request wrapper `utils/api_client.py`. Booking tests start the booking server for each test (the `booking_server` fixture in `tests/conftest.py`) and call it over HTTP; the database tests also read the SQLite file with SQL. The booking rules tests call the booking store directly, without HTTP.

```mermaid
flowchart LR
    subgraph T["tests/ (pytest)"]
        J["JSONPlaceholder tests<br/>smoke, POS, BND, NEG, ERR, REP"]
        BA["Booking API tests<br/>test_booking_api.py"]
        BD["Booking database tests<br/>test_booking_db.py"]
        BR["Booking rules tests<br/>test_booking_rules.py"]
    end
    J -->|"utils/api_client.py"| API["JSONPlaceholder /posts<br/>(third party, HTTPS)"]
    BA -->|"HTTP"| SRV["app/booking_server.py<br/>(started per test)"]
    BD -->|"HTTP"| SRV
    SRV --> SVC["app/booking_service.py<br/>BookingStore"]
    SVC --> DB[("SQLite")]
    BD -. "SQL checks" .-> DB
    BR -->|"direct calls"| SVC
```

Supporting tools sit beside the suite: `tools/explore_api.py` records real API responses, `tools/traceability/` compares the Test IDs in `docs/test_plan.md` with those in `tests/`, and `tools/status_page/` builds the status page. See [Project Structure](#project-structure) for the folder layout.

## Tech Stack

| Tool | Version | Role |
|---|---|---|
| Python | 3.11, 3.13 | Language |
| SQLite | built into Python | Storage of the booking service |
| pytest | 9.1.1 | Test framework |
| requests | 2.34.2 | HTTP client |
| pytest-html | 4.2.0 | HTML report |
| GitHub Actions | - | Continuous integration |

## Project Structure

```text
api-test-portfolio/
├── .alaakita/                    Merge gate settings and expected changes
├── .github/workflows/
│   ├── tests.yml                 CI workflow: API tests
│   └── alaakita-gate.yml         CI workflow: AlaAkita Gate (merge gate)
├── app/
│   ├── booking_service.py        Booking rules and SQLite storage
│   └── booking_server.py         HTTP layer (testing only)
├── tests/
│   ├── conftest.py               Shared settings: report environment filter
│   ├── test_smoke.py             Smoke test
│   ├── test_posts_positive.py    POS-01 to POS-09
│   ├── test_posts_schema.py      POS-10, POS-11
│   ├── test_posts_boundary.py    BND-01 to BND-06
│   ├── test_posts_negative.py    NEG-01 to NEG-05
│   ├── test_error_handling.py    ERR-01, ERR-02
│   ├── test_repeat_requests.py   REP-01, REP-02
│   ├── test_booking_api.py       BKG-01 to 14, 23 to 28, 31
│   ├── test_booking_rules.py     BKG-15, 32
│   └── test_booking_db.py        BKG-16 to 22, 29, 30, 33
├── utils/
│   ├── api_client.py             Request wrapper: base URL, timeout, logging
│   └── config.py                 Settings
├── data/                         Test data
├── tools/
│   ├── explore_api.py            Observation tool: records real API responses
│   ├── test_explore_api.py       Unit tests of explore_api.py
│   ├── traceability/             Test ID comparison between the test plan and the tests
│   ├── status_page/              Builds the test status page published with GitHub Pages
│   └── alaakita/                 AlaAkita Gate, change studio, ship flow, environment check, repeated-error counter
├── docs/
│   ├── test_plan.md              Scope, priorities, test cases and their basis
│   ├── api_observed.md           Initial recorded responses
│   ├── api_notes.md              Exploration summary and known limitations
│   ├── observations/             Timestamped observation records and index
│   ├── overview_v4.png           Overview diagram shown in the README
│   ├── overview_v3.png           Earlier version, kept for reference (67 tests)
│   ├── overview_v2.png           Earlier version, kept for reference (54 tests)
│   ├── overview.png              Earlier version, kept for reference (25 tests)
│   ├── GUIDE.zh-TW.md            Project guide (Traditional Chinese)
│   └── USAGE.zh-TW.md            User manual (Traditional Chinese)
├── AGENTS.md                     Rules for coding agents working in this repository
├── Dockerfile                    Container image that runs the tests
├── .dockerignore                 Files left out of the container build
├── pytest.ini
└── requirements.txt
```

## Prerequisites

- Python 3.11 or later
- Network access to `https://jsonplaceholder.typicode.com`

No account or API key is required. SQLite is part of Python, so no database server is needed.

The booking tests use only the local machine and do not need network access.

## Setup

Commands are shown for Windows PowerShell and are run from the project root.

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

## Environment Variables

All variables are optional.

| Variable | Default | Purpose |
|---|---|---|
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | Base URL of the API under test |
| `REPORT_FULL_ENVIRONMENT` | not set | Set to `1` to keep full machine details in a local report. Ignored on CI |

## How to Run

| Goal | Command |
|---|---|
| Run all tests | `.\.venv\Scripts\python.exe -m pytest` |
| Run all tests in a container | `docker build -t api-test-portfolio .` then `docker run --rm -v "${PWD}\reports:/work/reports" api-test-portfolio` |
| Run the booking tests only | `.\.venv\Scripts\python.exe -m pytest tests/test_booking_api.py tests/test_booking_rules.py tests/test_booking_db.py` |
| Run only the tests that need no internet | `.\.venv\Scripts\python.exe -m pytest -m "not external"` |
| Start the booking service by hand | `.\.venv\Scripts\python.exe -m app.booking_server --port 8000` |
| Run the smoke test only | `.\.venv\Scripts\python.exe -m pytest -m smoke` |
| Run one file | `.\.venv\Scripts\python.exe -m pytest tests/test_posts_positive.py` |
| Record current API behavior | `.\.venv\Scripts\python.exe tools/explore_api.py` |
| Compare Test IDs in the test plan with the tests | `.\.venv\Scripts\python.exe tools/traceability/trace_summary.py` |
| Run the unit tests of the traceability tool | `.\.venv\Scripts\python.exe -m unittest discover -s tools/traceability -p "test_*.py"` |

The container runs the same tests as `pytest` on Python 3.13 and writes the HTML report to the mounted `reports` folder. It was built and run on Windows with Docker Desktop. CI does not build the image, so a change that breaks the `Dockerfile` is not detected by CI. The tests call JSONPlaceholder, so the container needs internet access.

A successful run ends with a line like:

```
69 passed in ...s
```

## Reports

- **Local:** each run writes `reports/report.html`, a single file that opens offline.
- **CI:** the workflow runs on every push and pull request and once a week, and it can be started by hand. Each run publishes one report per Python version. Open a run on the [Actions page](https://github.com/alaakita-code/api-test-portfolio/actions) and download it from the **Artifacts** section.
- **Traceability summary:** each CI run compares the Test IDs in `docs/test_plan.md` with the Test IDs in `tests/` and writes a table to the job summary. The step fails when an ID exists on only one side.
- **Status page:** on `main`, the workflow builds a page with the pass and fail counts of the latest run and publishes it with GitHub Pages. Test names, failure messages and file paths are not included.
- **Merge gate:** `main` accepts changes only through pull requests. A pull request can be merged only after the API tests pass on both Python versions and the AlaAkita Gate passes. The gate checks that each change lands where `.alaakita/expect.txt` says it should.

The report keeps version information only. Details of the machine that ran the tests are filtered out by default.

## CI/CD

[![API tests](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/tests.yml)
[![AlaAkita Gate](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml/badge.svg)](https://github.com/alaakita-code/api-test-portfolio/actions/workflows/alaakita-gate.yml)

| Workflow | File | Runs on | Content |
|---|---|---|---|
| API tests | `.github/workflows/tests.yml` | every push, every pull request, weekly schedule, manual run | Jobs `Python 3.11` and `Python 3.13` (ubuntu-latest): install dependencies, run the unit tests of the traceability tool, the status page tool and `tools/explore_api.py`, run pytest with a JUnit file, write the traceability summary, upload the HTML report and the test results as artifacts. Job `Status page`: runs only on `main`, after the tests, and publishes the page with GitHub Pages. Job `Tool tests (observe)`: runs the unit tests of `tools/alaakita` (ubuntu-latest, Python 3.13); it is for observation only, is not a required check, and a failing test does not fail the run |
| AlaAkita Gate | `.github/workflows/alaakita-gate.yml` | pull requests, pushes to `main`, manual run | Runs `tools/alaakita/gate.py` against the base commit and checks the change against `.alaakita/expect.txt` |

`main` accepts changes only through pull requests. The required checks are `API tests / Python 3.11`, `API tests / Python 3.13` and `AlaAkita Gate / gate`. See [Reports](#reports) for the artifacts, the traceability summary and the status page. For how a change moves from a branch to `main`, see the [project guide](docs/GUIDE.zh-TW.md) (Traditional Chinese).

## Results

| Result | Value | Source |
|---|---|---|
| Automated tests | 69 (27 JSONPlaceholder, 42 booking service) | [Test Coverage](#test-coverage) |
| Statement coverage of `app/` | 87% (152 of 175 statements executed) | Coverage table in the job summary of the CI run; branch coverage is not measured |
| Test IDs in the test plan | 59 planned, 59 implemented, 59 passed, 0 not passed; 1 further test (smoke) has no Test ID | Traceability summary of the CI run on 2026-12-24 |
| Pass rate on Python 3.11 and 3.13 | 69 / 69 on each | [Status page](https://alaakita-code.github.io/api-test-portfolio/) |
| Generated cases compared with a reference model | 500 generated bookings and 500 generated changes | [Test Coverage](#test-coverage) |
| Scheduled weekly runs | The runs of 2026-12-14 and 2026-12-21 succeeded in all jobs | [Actions page](https://github.com/alaakita-code/api-test-portfolio/actions) |
| Duration of one Python job | about 30 to 45 seconds in recent runs | [Actions page](https://github.com/alaakita-code/api-test-portfolio/actions) |
| Required checks before a merge | 3 | [CI/CD](#cicd) |

## API Observation Records

`tools/explore_api.py` records the actual responses of the API and compares them with the previous run, so that a change in API behavior is detected rather than assumed.

Each run writes two records:

| Record | Location | Committed | Content |
|---|---|---|---|
| Public | `docs/observations/` | Yes | Status codes, body structure, selected headers |
| Full | `observations_local/` | No | All headers, full error messages, machine details |

The full record stays on the local machine for troubleshooting. Only the public record is published.

The committed public records in `docs/observations/` are listed in `docs/observations/INDEX.md`, one row per run.

## Limitations

Booking service:

- For testing only. It has no authentication, ignores time zones and is not deployed.
- SQLite allows one writer at a time, so the results say nothing about high-concurrency systems.
- Concurrency defects are probabilistic. A passing run does not prove there is no race condition.

JSONPlaceholder:

- JSONPlaceholder fakes all write operations. POST, PUT, PATCH and DELETE return a realistic response but save nothing, so read-after-write consistency cannot be tested.
- The API has no authentication and does not validate input. Permission tests and input validation tests are out of scope.
- For an id that does not exist, PUT returns 404 whereas DELETE returns 200. The tests record this behavior as observed (NEG-04, NEG-05).
- GET responses are served from a CDN cache. The repeat-request test for GET may verify the cache rather than the origin server.
- The suite depends on a third-party service. A failure caused by an outage is an environment problem, not a defect in the tests.
- Concurrency and load tests are not run against this third-party service.

A passing run indicates that the covered behavior matches the recorded expectations. It does not demonstrate that the API is free of defects.

## Future Improvements

Candidates. None of them is scheduled.

- Add screenshots of the HTML report and the status page to this README.
- Make the unit tests of `tools/alaakita` a required check. They currently run in the `Tool tests (observe)` job, which is for observation only and does not block a merge.

## Documentation

- [Project guide (Traditional Chinese)](docs/GUIDE.zh-TW.md)
- [Test plan](docs/test_plan.md)
- [User manual (Traditional Chinese)](docs/USAGE.zh-TW.md)
- [API exploration notes](docs/api_notes.md)
