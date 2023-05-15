# syntax=docker/dockerfile:1

FROM python:3.10-slim-buster

RUN mkdir /app
COPY /app /app

COPY pyproject.toml /app
COPY poetry.lock /app

WORKDIR /app

ENV PYTHONPATH=${PYTHONPATH}:${PWD}

RUN pip3 install poetry
RUN poetry config virtualenvs.create false
RUN poetry install --no-dev


CMD ["python3", "-m" , "app"]
