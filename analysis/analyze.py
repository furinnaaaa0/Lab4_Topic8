import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import pearsonr

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "dataset.csv"


def load_dataset():
    try:
        df = pd.read_csv(DATASET_PATH)
        print("Датасет успешно загружен!")
        return df
    except Exception as error:
        print(f"Ошибка загрузки датасета: {error}")
        return None


def analyze_dataset():
    df = load_dataset()

    if df is None:
        return

    print("\n--- ОБЩАЯ СТАТИСТИКА ---")
    print(f"Количество песен: {len(df)}")
    print(f"Количество жанров: {df['track_genre'].nunique()}")
    print(f"Средняя популярность: {df['popularity'].mean():.2f}")
    print(f"Средняя энергичность: {df['energy'].mean():.2f}")
    print(f"Средняя продолжительность: {df['duration_ms'].mean() / 60000:.2f} мин.")

    print("\n--- ПРОВЕРКА ГИПОТЕЗЫ ---")

    valid_data = df[['energy', 'popularity']].dropna()

    correlation, p_value = pearsonr(
        valid_data['energy'],
        valid_data['popularity']
    )

    print(f"Коэффициент корреляции Пирсона: {correlation:.4f}")
    print(f"P-value: {p_value:.6f}")

    if p_value < 0.05 and correlation > 0:
        print("Вывод: обнаружена статистически значимая положительная связь.")
    elif p_value < 0.05 and correlation < 0:
        print("Вывод: обнаружена статистически значимая отрицательная связь.")
    else:
        print("Вывод: статистически значимая линейная связь не обнаружена.")

    print("\n--- ТОП-10 ЖАНРОВ ---")
    print(df['track_genre'].value_counts().head(10))


if __name__ == "__main__":
    analyze_dataset()
