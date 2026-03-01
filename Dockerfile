FROM debian:13-slim AS build
RUN apt-get update && \
    apt-get install --no-install-suggests --no-install-recommends --yes python3-venv && \
    python3 -m venv /venv && \
    /venv/bin/pip install --upgrade pip wheel

FROM build AS build-venv
COPY requirements.txt /requirements.txt
RUN /venv/bin/pip install --disable-pip-version-check -r /requirements.txt

FROM gcr.io/distroless/python3-debian13:nonroot
COPY --from=build-venv /venv /venv
COPY ./main.py /app/main.py
COPY ./stream_server.py /app/stream_server.py
WORKDIR /app
ENTRYPOINT ["/venv/bin/python3", "main.py"]
