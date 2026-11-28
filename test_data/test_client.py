"""Автоматическая проверка API и визуализация результата."""

from pathlib import Path
import requests
import matplotlib.pyplot as plt
import numpy as np

BASE_URL = "http://127.0.0.1:8000"
DATA_FILE = Path(__file__).with_name("raw_signal.txt")
FS = 250.0


def main():
    with DATA_FILE.open("rb") as f:
        response = requests.post(
            f"{BASE_URL}/analyze",
            params={"fs": FS},
            files={"file": (DATA_FILE.name, f, "text/plain")},
            timeout=60,
        )
    response.raise_for_status()
    result = response.json()

    print("Статус:", result["status"])
    print("Обнаружено R-пиков:", len(result["detected_events"]))
    print("Рассчитанные параметры:")
    for key, value in result["calculated_features"].items():
        print(f"  {key}: {value}")

    raw = np.asarray(result["raw_signal"])
    filtered = np.asarray(result["filtered_signal"])
    peaks = np.asarray(result["detected_events"], dtype=int)
    time = np.arange(raw.size) / FS

    fig, axes = plt.subplots(2, 1, figsize=(13, 7), sharex=True)
    axes[0].plot(time, raw, linewidth=0.8)
    axes[0].set_title("Исходный синтетический сигнал ЭКГ")
    axes[0].set_ylabel("Амплитуда, усл. ед.")
    axes[0].grid(True)

    axes[1].plot(time, filtered, linewidth=0.8, label="После фильтрации")
    if peaks.size:
        axes[1].scatter(peaks / FS, filtered[peaks], color="red", s=18, label="R-пики")
    axes[1].set_title("Отфильтрованный сигнал и обнаруженные R-пики")
    axes[1].set_xlabel("Время, с")
    axes[1].set_ylabel("Амплитуда, усл. ед.")
    axes[1].legend()
    axes[1].grid(True)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
