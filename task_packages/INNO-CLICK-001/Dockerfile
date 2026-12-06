# Task environment for INNO-CLICK-001
# Base image: python:3.10-slim (repo requires Python >= 3.10).
# NOTE: this is a spec file. Do NOT build it on the hackathon VM
# (no Docker daemon there); it is validated by running pytest directly.
FROM python:3.10-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Check out the repository at the base commit (the task starting point).
RUN git clone https://github.com/pallets/click . \
    && git checkout 5e7cf6b6db197de4259e91b299bd4313beb481b4

# Install the package (editable) and the test runner.
RUN pip install --no-cache-dir -e . \
    && pip install --no-cache-dir pytest

# The test patch is applied by the harness before evaluation; the
# reference patch is the gold solution and must NOT be applied here.
CMD ["pytest", "tests/", "-x", "-q"]
