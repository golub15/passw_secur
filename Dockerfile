# syntax=docker/dockerfile:1

FROM python:3.9-slim-buster

WORKDIR /app
COPY . .

RUN pip3 install poetry==1.5.0
RUN poetry config virtualenvs.create false
RUN poetry install 


CMD ["python3", "-m" , "app"]
