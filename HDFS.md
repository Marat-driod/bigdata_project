# Хранение данных и HDFS (неделя 2)

> Стенда HDFS в проекте нет. Структура реализована на локальном диске, а команды HDFS ниже показаны как целевой сценарий и **не выполнялись**.

## Зоны хранения

| Зона | Локально | В HDFS (целевой сценарий) | Содержимое |
|---|---|---|---|
| raw | `data/raw/` | `/user/student/olist/raw/` | Исходные CSV без изменений (9 файлов, ~126 МБ) |
| processed | `data/processed/` | `/user/student/olist/processed/` | Очищенная таблица продаж `sales_clean.parquet` |
| outputs | `outputs/` | `/user/student/olist/outputs/` | Графики и отчёт о качестве |

Принцип: raw никогда не меняется, вся обработка пишет только в processed. Так любой этап можно перезапустить.

## Команды HDFS (целевой сценарий)

```
hdfs dfs -mkdir -p /user/student/olist/raw
hdfs dfs -mkdir -p /user/student/olist/processed
hdfs dfs -put data/raw/*.csv /user/student/olist/raw/
hdfs dfs -ls /user/student/olist/raw
hdfs dfs -du -h /user/student/olist/raw
hdfs dfs -put data/processed/sales_clean.parquet /user/student/olist/processed/
hdfs dfs -get /user/student/olist/processed/sales_clean.parquet ./check/
hdfs fsck /user/student/olist -files -blocks
```

Чтение из HDFS в Spark отличалось бы только путём: `spark.read.csv("hdfs:///user/student/olist/raw/olist_orders_dataset.csv", header=True)`.

## Репликация и блоки

- HDFS режет файл на блоки (по умолчанию 128 МБ) и хранит каждый блок в нескольких копиях (по умолчанию **3** реплики) на разных узлах.
- Если узел выходит из строя, блоки восстанавливаются с других узлов, данные не теряются.
- Наши файлы малы (самый крупный ~61 МБ, `olist_geolocation`), поэтому каждый занимал бы один блок. Для таких объёмов HDFS избыточен, но структура и принципы сохранены.
- Фактор репликации можно менять: `hdfs dfs -setrep 2 /user/student/olist/raw`.

## Формат хранения

- **raw:** CSV (текст, удобно для обмена).
- **processed:** Parquet. Колоночный формат со сжатием: одна таблица продаж из 6 колонок занимает 4,4 МБ против 33,8 МБ у четырёх исходных CSV. Колоночный формат читает только нужные колонки.
- Сравнение неполное: часть выигрыша даёт отбор нужных колонок, а не только формат.

## Контроль качества данных

Проверки выполняет `src/etl.py` и сохраняет результат в `outputs/quality_report.json`:

| Шаг | Строк после шага |
|---|---|
| Исходная таблица продаж (join 4 таблиц) | 112 650 |
| Удалены строки с пропусками в ключевых полях | 112 650 |
| Удалены дубликаты (`order_id`, `order_item_id`) | 112 650 |
| Удалены строки с ценой <= 0 | 112 650 |
| Оставлены только доставленные заказы | 110 197 |

В чистой таблице пропусков нет, `assert` в скрипте останавливает ETL, если они появятся. Набор Olist исходно чистый, поэтому очистка ничего не удалила, кроме недоставленных заказов (2 453 строки).
