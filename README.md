# Сборы в поездку

Лабораторная работа №6. Тема №8 - список вещей в поездку.

## Возможности

- Добавление вещи.
- Отметка упакованной вещи и снятие отметки.
- Удаление вещи.
- Просмотр списка и количества упакованных вещей.

## Технологии

Python 3.13, FastAPI, Uvicorn, SQLite.
Данные сохраняются в базе SQLite.
Код и документация разработаны с помощью ChatGPT.

## Документация

https://aleksandra1725.github.io/packing-api/

## Docker-образ

ghcr.io/aleksandra1725/packing-api:latest

Образ публичный, скачивание не требует авторизации.

Запуск:

    docker run --rm -p 127.0.0.1:8767:8080 -v packing-data:/data ghcr.io/aleksandra1725/packing-api:latest

Документация запущенного сервера:

http://127.0.0.1:8767/docs

Том packing-data сохраняет вещи после удаления контейнера.

## Тесты

    python -m unittest -v

9 тестов проверяют API, добавление и удаление вещей,
отметки упаковки, неверные данные и сохранение в базе.

## GitHub Actions

- Tests — тесты при push в main и создании Pull Request.
- Publish documentation — публикация документации в GitHub Pages.
- Publish Docker image — тестирование, сборка и публикация в GHCR.