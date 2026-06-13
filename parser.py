"""
Парсер книжного каталога books.toscrape.com (HTML-скрейпинг через BeautifulSoup).

Что делает:
    1. Обходит все страницы каталога (пагинация page-1.html ... page-N.html).
    2. На каждой странице находит карточки книг и достаёт из HTML:
       название, цену, рейтинг (звёзды), наличие, ссылку на книгу.
    3. Сохраняет результат в CSV.

books.toscrape.com — учебный сайт, специально созданный для тренировки скрейпинга,
парсить его разрешено. Между запросами выдерживаем паузу — хорошая привычка.

Запуск:
    python parser.py
"""

import csv
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# На Windows консоль по умолчанию плохо печатает не-ASCII — переводим вывод в UTF-8.
sys.stdout.reconfigure(encoding="utf-8")

# --- Константы ----------------------------------------------------------------

# Шаблон адреса страницы каталога. {page} подставим числом 1, 2, 3, ...
PAGE_URL = "https://books.toscrape.com/catalogue/page-{page}.html"

HEADERS = {
    "User-Agent": "books-scraper/1.0 (educational portfolio project)",
}

# Пауза между запросами (в секундах) — чтобы не нагружать сайт. Вежливость.
DELAY = 0.3

# Словами рейтинг записан в классе тега (class="star-rating Three").
# Переводим слово в число.
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def fetch_page(session: requests.Session, page: int) -> BeautifulSoup | None:
    """Скачивает одну страницу каталога и возвращает объект BeautifulSoup.

    Если страница не существует (код 404) — возвращает None: это сигнал,
    что каталог закончился и пора останавливаться.
    """
    url = PAGE_URL.format(page=page)
    response = session.get(url, timeout=10)

    if response.status_code == 404:
        return None
    response.raise_for_status()

    # Парсим именно response.content (байты): так BeautifulSoup сам определит
    # кодировку из HTML и символ фунта £ прочитается корректно.
    return BeautifulSoup(response.content, "lxml")


def parse_price(text: str) -> float | None:
    """Достаёт число из строки цены вида '£51.77' -> 51.77."""
    match = re.search(r"\d+(?:\.\d+)?", text)
    return float(match.group()) if match else None


def parse_rating(article) -> int | None:
    """Достаёт рейтинг (1..5) из класса тега <p class='star-rating Three'>."""
    p = article.select_one("p.star-rating")
    if not p:
        return None
    # У тега два класса: 'star-rating' и слово рейтинга. Берём слово из словаря.
    for cls in p.get("class", []):
        if cls in RATING_WORDS:
            return RATING_WORDS[cls]
    return None


def parse_book(article, base_url: str) -> dict:
    """Достаёт данные одной книги из её карточки (тег <article class='product_pod'>).

    Аргументы:
        article: тег карточки книги.
        base_url: адрес страницы — нужен, чтобы достроить относительную ссылку.
    """
    # Название лежит в атрибуте title тега <a> внутри <h3>.
    link = article.select_one("h3 a")
    title = link.get("title") if link else None
    # Ссылка на карточке относительная (../../..) — превращаем в абсолютную.
    book_url = urljoin(base_url, link.get("href")) if link else None

    price_tag = article.select_one("p.price_color")
    price = parse_price(price_tag.get_text()) if price_tag else None

    # Наличие: текст вида 'In stock' внутри <p class='instock availability'>.
    stock_tag = article.select_one("p.instock.availability")
    availability = stock_tag.get_text(strip=True) if stock_tag else None

    return {
        "title": title,
        "price_gbp": price,
        "rating": parse_rating(article),
        "availability": availability,
        "url": book_url,
    }


def collect_books() -> list[dict]:
    """Обходит все страницы каталога и собирает список книг."""
    session = requests.Session()
    session.headers.update(HEADERS)

    books: list[dict] = []
    page = 1

    while True:
        soup = fetch_page(session, page)
        if soup is None:
            break  # страниц больше нет — каталог закончился

        # На странице каждая книга — это <article class="product_pod">.
        articles = soup.select("article.product_pod")
        if not articles:
            break

        base_url = PAGE_URL.format(page=page)
        for article in articles:
            books.append(parse_book(article, base_url))

        print(f"Страница {page}: собрано {len(articles)} книг (всего {len(books)})")
        page += 1
        time.sleep(DELAY)  # вежливая пауза между запросами

    return books


def save_to_csv(books: list[dict], path: Path) -> None:
    """Сохраняет список книг в CSV (utf-8-sig — корректно открывается в Excel)."""
    if not books:
        print("Нечего сохранять: список книг пуст.")
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(books[0].keys())

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(books)

    print(f"Готово: сохранено {len(books)} книг в {path}")


def main(output: str) -> None:
    books = collect_books()
    save_to_csv(books, Path(output))


if __name__ == "__main__":
    OUTPUT_FILE = "data/books.csv"
    main(OUTPUT_FILE)
