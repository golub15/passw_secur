# syntax=docker/dockerfile:1

FROM python:3.8-slim-buster

WORKDIR /app

#COPY requirements.txt requirements.txt
RUN pip install git+https://github.com/Tishka17/aiogram_dialog
RUN pip install tortoise-orm


COPY . .

# CMD ["python3", "-m" , "app"]