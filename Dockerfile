# syntax=docker/dockerfile:1

FROM python:3.8-slim-buster

WORKDIR /app

COPY requirements.txt requirements.txt

RUN pip3 install tortoise-orm=0.19.3
RUN pip3 install aiogram-dialog==2.0.0b18


COPY . .

# CMD ["python3", "-m" , "app"]