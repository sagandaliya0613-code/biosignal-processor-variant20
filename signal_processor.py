"""Математическая обработка ЭКГ: фильтрация, R-пики, Mo, AMo и SI."""

import numpy as np
from scipy.signal import butter, sosfiltfilt, find_peaks

from config import (
    FILTER_ORDER, LOWCUT_HZ, HIGHCUT_HZ,
    MIN_RR_SECONDS, R_PEAK_PROMINENCE,
    RR_HISTOGRAM_BIN_SECONDS,
)


def filter_signal(raw_data: np.ndarray, fs: float) -> np.ndarray:
    """ФВЧ/ФНЧ в составе полосового фильтра Баттерворта 0,5–40 Гц."""
    data = np.asarray(raw_data, dtype=float)
    if data.ndim != 1 or data.size < 20:
        raise ValueError("Сигнал должен быть одномерным и содержать не менее 20 отсчетов.")
    if fs <= 2 * HIGHCUT_HZ:
        raise ValueError(f"Частота дискретизации должна быть выше {2 * HIGHCUT_HZ:g} Гц.")
    if not np.all(np.isfinite(data)):
        raise ValueError("Сигнал содержит NaN или бесконечные значения.")

    sos = butter(
        FILTER_ORDER,
        [LOWCUT_HZ, HIGHCUT_HZ],
        btype="bandpass",
        fs=fs,
        output="sos",
    )
    # Фильтрация вперед-назад уменьшает фазовое искажение.
    return sosfiltfilt(sos, data)


def detect_events(filtered_data: np.ndarray, fs: float) -> list[int]:
    """Возвращает индексы R-пиков в отфильтрованном сигнале."""
    x = np.asarray(filtered_data, dtype=float)
    if x.size == 0:
        return []

    # Положительные R-пики; расстояние исключает физиологически слишком
    # частые повторные срабатывания. Порог prominence адаптируется к записи.
    robust_scale = np.percentile(np.abs(x), 95)
    prominence = max(R_PEAK_PROMINENCE * robust_scale, 0.05 * np.std(x))
    distance = max(1, int(MIN_RR_SECONDS * fs))
    peaks, _ = find_peaks(x, distance=distance, prominence=prominence)
    return peaks.astype(int).tolist()


def calculate_rr_intervals(event_indices: list[int], fs: float) -> np.ndarray:
    """Переводит расстояния между соседними R-пиками в секунды."""
    if len(event_indices) < 2:
        return np.array([], dtype=float)
    return np.diff(np.asarray(event_indices, dtype=float)) / fs


def extract_features(
    filtered_data: np.ndarray,
    event_indices: list[int],
    fs: float,
) -> dict:
    """Рассчитывает Mo, AMo и индекс напряжения Баевского SI."""
    rr = calculate_rr_intervals(event_indices, fs)
    if rr.size < 2:
        raise ValueError(
            "Недостаточно обнаруженных R-пиков для расчета RR, Mo, AMo и SI. "
            "Проверьте сигнал и частоту дискретизации."
        )

    # Вариационный ряд RR группируется по интервалам фиксированной ширины.
    bin_width = RR_HISTOGRAM_BIN_SECONDS
    lower = np.floor(np.min(rr) / bin_width) * bin_width
    upper = np.ceil(np.max(rr) / bin_width) * bin_width + bin_width
    bins = np.arange(lower, upper + bin_width * 0.5, bin_width)
    counts, edges = np.histogram(rr, bins=bins)

    modal_bin = int(np.argmax(counts))
    mo = float((edges[modal_bin] + edges[modal_bin + 1]) / 2.0)
    amo = float(counts[modal_bin] / rr.size * 100.0)
    variation_range = float(np.max(rr) - np.min(rr))

    if variation_range <= 0:
        si = None
    else:
        # Формула индекса напряжения Баевского:
        # SI = AMo / (2 * Mo * (RRmax - RRmin)).
        # Mo и вариационный размах выражены в секундах, AMo — в процентах.
        si = float(amo / (2.0 * mo * variation_range))

    return {
        "Mo_seconds": mo,
        "AMo_percent": amo,
        "RR_range_seconds": variation_range,
        "SI_arbitrary_units": si,
        "RR_mean_seconds": float(np.mean(rr)),
        "RR_count": int(rr.size),
        "histogram_bin_seconds": bin_width,
        "SI_note": (
            "SI = AMo / (2 × Mo × (RRmax − RRmin)); "
            "Mo и размах RR в секундах, AMo в процентах. "
            "При нулевом размахе SI не определяется."
        ),
    }


def process_biosignal(raw_signal_list: list, fs: float = 250.0) -> dict:
    """Полный конвейер обработки одной записи ЭКГ."""
    raw = np.asarray(raw_signal_list, dtype=float)
    if raw.ndim != 1:
        raise ValueError("Ожидается один канал ЭКГ (один столбец чисел).")
    filtered = filter_signal(raw, fs)
    events = detect_events(filtered, fs)
    features = extract_features(filtered, events, fs)
    return {
        "raw_signal": raw.tolist(),
        "filtered_signal": filtered.tolist(),
        "detected_events": events,
        "calculated_features": features,
    }
