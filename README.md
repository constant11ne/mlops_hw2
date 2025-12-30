# HW Real-time Fraud Detection (Kafka + Postgres + UI)

Домашка по Семинару 5.  

---

## Что тут вообще происходит

Поток `test.csv` → Kafka → модель → Kafka → Postgres → UI.

1. `producer` читает `input/test.csv` и построчно посылает транзакции в Kafka `transactions`.
2. `fraud_scoring`:
   - забирает сообщения из `transactions`,
   - прогоняет через `preprocess` + CatBoost-модель из HW3,
   - пишет результат (`transaction_id`, `score`, `fraud_flag`) в топик `scores`.
3. `writer_service` слушает `scores` и записывает их в таблицу `fraud_scores` в Postgres.
4. `ui_service` ходит в Postgres и рисует дашборд:
   - последние 10 фрод-транзакций,
   - гистограмма скоров (**Last 100** или **All time**, для All time — лог-шкала),
   - всё автообновляется каждые 5 секунд.

Batch-сценарий HW3 (прочитать `test.csv` с диска и сделать `sample_submission.csv`) при этом не ломается.

---

## Скриншоты UI

Главный экран дашборда:

![Dashboard overview](docs/1.png)

Гистограмма скоров в режиме All time (log scale):

![Score histogram (log scale)](docs/2.png)

---

## Подготовка данных

В корне проекта:

```bash
# кладём test.csv из соревнования
cp /path/to/test.csv input/test.csv
````

---

## Быстрый запуск

Поднимаем всё сразу: Kafka, Postgres, scoring, writer, UI.

```bash
docker compose up -d
```

Заливаем данные в Kafka:

```bash
docker compose run --rm producer
```

Открываем дашборд:

```text
http://localhost:8000/
```

Что там есть:

* **Latest fraud transactions**
  Таблица из 10 последних записей, где `fraud_flag = TRUE`.
* **Score distribution**
  Гистограмма с переключателем:

  * `Last 100` — последние 100 скоров (обычная шкала);
  * `All time` — все скоры, ось Y в логарифмическом масштабе.
* Всё автообновляется каждые 5 секунд без перезагрузки страницы.

Если что-то обновили в коде UI, пересобираем только этот сервис:

```bash
docker compose build ui_service
docker compose up -d ui_service
```

---

## Минимальный сценарий

Если нужен только стриминговый скоринг:

```bash
docker compose up -d kafka zookeeper fraud_scoring
docker compose run --rm producer
```

В этом режиме:

* `transactions` → `fraud_scoring` → `scores`,

---

## Структура

```text
project/
  model/
    model.pkl                # обученная CatBoost-модель из HW3
  scripts/
    preprocess.py            # тот же препроцессинг, что и в batch-сервисе
  streaming/
    consumer.py              # Kafka → модель → Kafka
    producer.py              # test.csv → Kafka
  writer/
    writer_service.py        # Kafka(scores) → Postgres
    init.sql                 # создание таблицы fraud_scores
  ui/
    app.py                   # Flask UI-дэшборд
  docker/
    fraud_service.Dockerfile # образ для fraud_scoring / producer
    writer_service.Dockerfile
    ui_service.Dockerfile
  docker-compose.yml         # весь зоопарк: kafka, postgres, scoring, writer, ui, producer
  input/
    test.csv                 # твой входной файл (не коммитим в git)
```
