# plumber lab: builds v0.3.85 (vulnerable) and v0.3.87 (fixed) from source. LAB USE ONLY.
FROM golang:1.26 AS build
RUN apt-get update -q && apt-get install -y -q git && rm -rf /var/lib/apt/lists/*
COPY harness/main.go /harness/main.go
RUN for v in v0.3.85 v0.3.87; do \
      git clone -q --depth 1 --branch $v https://github.com/getplumber/plumber /src/$v && cd /src/$v && \
      cp .plumber.yaml internal/defaultconfig/default.yaml && \
      mkdir -p cmd/labinclude && cp /harness/main.go cmd/labinclude/ && \
      go build -o /out/$v/plumber . && go build -o /out/$v/labinclude ./cmd/labinclude; \
    done

FROM debian:stable-slim
RUN apt-get update -q && apt-get install -y -q git strace ca-certificates python3 && rm -rf /var/lib/apt/lists/*
COPY --from=build /out /opt/plumber
# A legitimately installed gitleaks stand-in for the benign run
RUN printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/gitleaks && chmod +x /usr/local/bin/gitleaks
COPY . /lab
WORKDIR /work
CMD ["sh", "/lab/inside.sh"]
