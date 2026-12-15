import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "dataset.csv"
GRAPHS_DIR = BASE_DIR / "graphs"


def create_graphs():
    try:
        df = pd.read_csv(DATASET_PATH)

        GRAPHS_DIR.mkdir(exist_ok=True)

        # 1. Распределение популярности песен
        plt.figure(figsize=(10, 6))
        plt.hist(df["popularity"], bins=30, edgecolor="black")
        plt.title("Распределение популярности песен")
        plt.xlabel("Популярность")
        plt.ylabel("Количество песен")
        plt.grid(axis="y", alpha=0.3)
        plt.savefig(GRAPHS_DIR / "popularity.png")
        plt.close()

        # 2. Связь энергичности и популярности
        plt.figure(figsize=(10, 6))
        plt.scatter(
            df["energy"],
            df["popularity"],
            alpha=0.15,
            s=8
        )
        plt.title("Зависимость популярности от энергичности")
        plt.xlabel("Энергичность")
        plt.ylabel("Популярность")
        plt.grid(alpha=0.3)
        plt.savefig(GRAPHS_DIR / "energy_popularity.png")
        plt.close()

        # 3. Матрица корреляций
        columns = [
            "popularity",
            "energy",
            "danceability",
            "valence",
            "acousticness",
            "instrumentalness"
        ]

        correlation = df[columns].corr()

        plt.figure(figsize=(9, 7))
        image = plt.imshow(correlation, cmap="coolwarm", vmin=-1, vmax=1)

        plt.colorbar(image, label="Коэффициент корреляции")
        plt.xticks(range(len(columns)), columns, rotation=45, ha="right")
        plt.yticks(range(len(columns)), columns)
        plt.title("Матрица корреляций музыкальных характеристик")

        for i in range(len(columns)):
            for j in range(len(columns)):
                plt.text(
                    j, i,
                    f"{correlation.iloc[i, j]:.2f}",
                    ha="center",
                    va="center"
                )

        plt.tight_layout()
        plt.savefig(GRAPHS_DIR / "correlation_matrix.png")
        plt.close()

        print("Все три графика успешно созданы!")
        print(f"Папка с графиками: {GRAPHS_DIR}")

    except Exception as error:
        print(f"Ошибка при построении графиков: {error}")


if __name__ == "__main__":
    create_graphs()
