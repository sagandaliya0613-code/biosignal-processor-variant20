"""Настройки обработки ЭКГ для варианта 20."""

FS_DEFAULT = 250.0
FILTER_ORDER = 4
LOWCUT_HZ = 0.5
HIGHCUT_HZ = 40.0

# Параметры поиска R-пиков.
MIN_RR_SECONDS = 0.30
# Минимальная выраженность пика относительно типичной амплитуды R.
R_PEAK_PROMINENCE = 0.45

# Ширина интервала гистограммы RR для оценки Mo и AMo.
RR_HISTOGRAM_BIN_SECONDS = 0.05
