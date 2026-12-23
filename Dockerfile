# Runs the test suite in a container.
#
# Build:  docker build -t api-test-portfolio .
# Run:    docker run --rm -v "${PWD}/reports:/work/reports" api-test-portfolio
#
# The suite calls a third-party demo API, so the container needs outbound
# network access. The HTML report is written to /work/reports.

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /work

# Dependencies first, so that this layer is reused when only the tests change.
COPY requirements.txt .
RUN python -m pip install -r requirements.txt

# Only what the tests need. Local files such as .env are never copied.
COPY pytest.ini .
COPY app ./app
COPY data ./data
COPY tests ./tests
COPY utils ./utils

# Run as a non-root user that can write the report directory.
RUN useradd --create-home tester \
    && mkdir reports \
    && chown tester reports
USER tester

CMD ["python", "-m", "pytest", "-p", "no:cacheprovider"]
