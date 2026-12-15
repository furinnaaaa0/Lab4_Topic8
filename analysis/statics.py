import pandas as pd
from pathlib import Path
from scipy.stats import pearsonr


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "dataset.csv"


def load_dataset():
    """Загружает датасет с музыкальными композициями."""
    try:
        df = pd.read_csv(DATASET_PATH)

        required_columns = [
            "track_genre",
            "popularity",
            "energy",
            "duration_ms"
        ]

        missing_columns = [
            column for column in required_columns
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"В датасете отсутствуют столбцы: {', '.join(missing_columns)}"
            )

        if df.empty:
            raise ValueError("Датасет не содержит данных.")

        return df

    except Exception as error:
        raise RuntimeError(
            f"Не удалось загрузить датасет: {error}"
        ) from error


def get_statistics():
    """Возвращает общую статистику музыкального датасета."""
    df = load_dataset()

    return {
        "tracks": len(df),
        "genres": df["track_genre"].nunique(),
        "avg_popularity": df["popularity"].mean(),
        "avg_energy": df["energy"].mean(),
        "avg_duration": df["duration_ms"].mean() / 60000
    }


def get_correlation():
    """Проверяет корреляцию между энергичностью и популярностью песен."""
    df = load_dataset()

    valid_data = df[["energy", "popularity"]].dropna()

    if len(valid_data) < 2:
        raise ValueError(
            "Недостаточно данных для проверки корреляции."
        )

    if (
        valid_data["energy"].nunique() < 2
        or valid_data["popularity"].nunique() < 2
    ):
        raise ValueError(
            "Невозможно рассчитать корреляцию: данные не имеют разброса."
        )

    correlation, p_value = pearsonr(
        valid_data["energy"],
        valid_data["popularity"]
    )

    if p_value < 0.05 and correlation > 0:
        conclusion = (
            "Обнаружена статистически значимая положительная связь."
        )
    elif p_value < 0.05 and correlation < 0:
        conclusion = (
            "Обнаружена статистически значимая отрицательная связь."
        )
    else:
        conclusion = (
            "Статистически значимая линейная связь не обнаружена."
        )

    return {
        "correlation": correlation,
        "p_value": p_value,
        "conclusion": conclusion
    }


def get_genres():
    """Возвращает десять самых распространённых жанров."""
    df = load_dataset()

    return df["track_genre"].value_counts().head(10)
