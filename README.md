# Обработка ЭКГ — вариант 20

## Назначение

REST API на FastAPI выполняет обработку одноканального ЭКГ-сигнала:

1. Полосовая фильтрация Баттерворта 4-го порядка, 0,5–40 Гц.
2. Обнаружение индексов R-пиков.
3. Расчет последовательности RR-интервалов.
4. Расчет статистических параметров вариационного ряда: Mo, AMo и индекса напряжения Баевского SI.

**Важно:** тестовая запись в `test_data/raw_signal.txt` синтетическая, а не медицинская запись человека. Проект учебный и не предназначен для постановки диагноза.

## Структура

```text
biosignal-processor-variant20/
├── app.py
├── signal_processor.py
├── config.py
├── requirements.txt
├── README.md
└── test_data/
    ├── raw_signal.txt
    └── test_client.py
```

## Запуск в Windows

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Либо:

```bash
uvicorn app:app --reload
```

Сервер: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs

## Запрос

В Swagger выберите `POST /analyze`, загрузите `test_data/raw_signal.txt` и укажите `fs=250`.

Пример через curl:

```bash
curl -X POST "http://127.0.0.1:8000/analyze?fs=250" \
  -F "file=@test_data/raw_signal.txt"
```

Файл должен содержать один числовой отсчет на строку. Частота дискретизации должна быть выше 80 Гц.

## Методика расчета

- `RR_i = (R_(i+1) - R_i) / fs`, секунды.
- RR-интервалы группируются в гистограмму с шириной интервала 0,05 с.
- `Mo` — середина модального интервала гистограммы RR.
- `AMo` — доля RR-интервалов модального интервала, выраженная в процентах.
- `RR_range = RR_max - RR_min`.
- `SI = AMo / (2 × Mo × RR_range)`.

В данной реализации Mo и RR_range выражены в секундах, AMo — в процентах. Если все RR одинаковы, вариационный размах равен нулю и SI не определяется.

## Тестирование

После запуска сервера в другом терминале выполните:

```bash
python test_data/test_client.py
```

Скрипт отправит тестовую запись, выведет рассчитанные показатели и построит графики исходного и фильтрованного сигнала с отмеченными R-пиками.

## Git: обязательная ветка dev и три коммита

```bash
git init
git checkout -b dev
git add .
git commit -m "Create project structure and API skeleton"
```

После реализации/проверки алгоритмов:

```bash
git add config.py signal_processor.py
git commit -m "Implement ECG filtering, R peak detection and Baevsky metrics"
```

После тестирования и документации:

```bash
git add .
git commit -m "Integrate API, test client and documentation"
```

Если репозиторий уже создан с веткой `main`, сначала создайте `dev` командой `git checkout -b dev`. Не выполняйте коммиты непосредственно в `main`.
