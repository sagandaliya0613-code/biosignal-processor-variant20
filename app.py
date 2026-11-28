"""REST API для обработки ЭКГ варианта 20."""

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import RedirectResponse
import numpy as np

from config import FS_DEFAULT
from signal_processor import process_biosignal

app = FastAPI(
    title="ECG Signal Processing API — Variant 20",
    description=(
        "Загрузка ЭКГ, полосовая фильтрация Баттерворта 0,5–40 Гц, "
        "обнаружение R-пиков и расчет Mo, AMo и SI Баевского."
    ),
    version="1.0.0",
)


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


@app.post("/analyze", summary="Фильтрация и анализ ЭКГ")
async def analyze_signal(
    file: UploadFile = File(..., description="TXT/CSV: один отсчет ЭКГ на строку"),
    fs: float = Query(FS_DEFAULT, gt=80, description="Частота дискретизации, Гц"),
):
    filename = (file.filename or "").lower()
    if not filename.endswith((".txt", ".csv")):
        raise HTTPException(status_code=400, detail="Разрешены только файлы .txt и .csv")

    try:
        content = (await file.read()).decode("utf-8-sig")
        # Поддерживается один столбец чисел; разделитель — запятая,
        # точка с запятой или пробел/перевод строки.
        normalized = content.replace(";", "\n").replace(",", "\n")
        values = np.fromstring(normalized, sep=" ")
        if values.size == 0:
            # Построчный разбор для обычного CSV/текстового файла.
            tokens = normalized.replace("\t", "\n").split()
            values = np.asarray([float(token) for token in tokens], dtype=float)
        if values.size < 20:
            raise ValueError("Файл пуст или содержит слишком мало числовых отсчетов.")
        if not np.all(np.isfinite(values)):
            raise ValueError("Файл содержит некорректные значения.")
        result = process_biosignal(values.tolist(), fs=fs)
        return {"status": "success", "fs": fs, "signal_type": "ECG", **result}
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Файл должен быть текстовым в кодировке UTF-8.")
    except (ValueError, FloatingPointError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка обработки: {exc}")
