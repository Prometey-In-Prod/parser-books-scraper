"""
Анализ собранного каталога книг: статистика по ценам и рейтингам + график.

Что делает:
    1. Читает data/books.csv (результат parser.py).
    2. Считает статистику по ценам и распределение рейтингов.
    3. Сохраняет график data/price_by_rating.png для README.

Запуск:
    python analyze.py
"""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

# На Windows консоль по умолчанию плохо печатает символ £ — переводим вывод в UTF-8.
sys.stdout.reconfigure(encoding="utf-8")

# Бэкенд без окна — просто сохраняем картинку в файл.
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (импорт после matplotlib.use — так надо)

CSV_PATH = Path("data/books.csv")
CHART_PATH = Path("data/price_by_rating.png")


def load_data(path: Path) -> pd.DataFrame:
    """Читает CSV в DataFrame."""
    if not path.exists():
        raise FileNotFoundError(
            f"Файл {path} не найден. Сначала запусти parser.py, чтобы собрать данные."
        )
    return pd.read_csv(path)


def print_summary(df: pd.DataFrame) -> None:
    """Печатает краткую сводку в консоль."""
    total = len(df)
    print("\n=== Сводка по каталогу ===")
    print(f"Всего книг:            {total}")
    print(f"Средняя цена (£):      {df['price_gbp'].mean():.2f}")
    print(f"Медианная цена (£):    {df['price_gbp'].median():.2f}")
    print(f"Мин / макс цена (£):   {df['price_gbp'].min():.2f} / {df['price_gbp'].max():.2f}")

    print("\nКоличество книг по рейтингу (звёзды):")
    for rating, count in df["rating"].value_counts().sort_index().items():
        print(f"  {rating}★  {count}")

    print("\nСредняя цена по рейтингу (£):")
    for rating, price in df.groupby("rating")["price_gbp"].mean().items():
        print(f"  {rating}★  {price:.2f}")


def make_chart(df: pd.DataFrame, path: Path) -> None:
    """Строит график средней цены по рейтингу и сохраняет PNG."""
    avg_price = df.groupby("rating")["price_gbp"].mean()
    if avg_price.empty:
        print("Недостаточно данных для графика.")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(avg_price.index.astype(str), avg_price.values, color="#0ca678")
    ax.set_title("Средняя цена книги по рейтингу (books.toscrape.com)")
    ax.set_xlabel("Рейтинг, звёзды")
    ax.set_ylabel("Средняя цена, £")

    # Подписываем значения над столбцами.
    for i, value in enumerate(avg_price.values):
        ax.text(i, value, f"{value:.2f}", ha="center", va="bottom")

    plt.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    print(f"\nГрафик сохранён: {path}")


def main() -> None:
    df = load_data(CSV_PATH)
    print_summary(df)
    make_chart(df, CHART_PATH)


if __name__ == "__main__":
    main()
