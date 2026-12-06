# Національний технічний університет "Харківський політехнічний інститут"

## Звіт про виконання лабораторної роботи №4

**з курсу "Прикладне програмування на Python"**

<br>

**Тема:** Застосування об'єктно-орієнтованого підходу в програмах на Python

<br>

**Виконав:** студент групи ІКМ-724в Д'яченко С. А.  
**Перевірив:** Дмитро Григорович Караман

<br>

**Харків, 2026**

---

## Мета роботи

Засвоїти використання об'єктно-орієнтованого підходу в Python на прикладі симулятора системи «розумний будинок». Навчитися застосовувати класи, успадкування, інкапсуляцію, поліморфізм, абстрактні класи, dataclasses та патерни Singleton і Strategy. Організувати моделювання кліматичних показників, збереження вимірювань і побудову графіків.

## 1. Опис завдання

Створити програму моніторингу температури, вологості й атмосферного тиску мережі IoT-сенсорів. Програма повинна зчитувати конфігурацію з INI, генерувати синтетичні вимірювання з добовими коливаннями та випадковим шумом і зберігати дані кожного сенсора в окремий файл.

### Індивідуальний варіант 20

| Параметр | Значення |
| --- | --- |
| Кількість сенсорів | 8 |
| Базова температура | 11.0 °C |
| Базова вологість | 85 % |
| Базовий тиск | 98500 Па |
| Тривалість | 72 години |
| Частота | 2 записи на годину, крок 30 хвилин |
| Початок | 20.11.2026 00:00 |
| Кінець | 23.11.2026 00:00 |
| Архітектурне завдання | D: патерн Strategy |

Відповідно до завдання D логіку збереження відділено від класів сенсорів. Створено абстрактний клас `SaveStrategy`, реалізації `CsvSaveStrategy` і `JsonSaveStrategy`. Об'єкт потрібної стратегії передається в конструктор сенсора. Чотири сенсори записують CSV, чотири — JSON. Є стандартні та розумні сенсори в обох форматах.

Обидві крайні часові мітки включено, як у циклі `while current <= end_dt` з методичних вказівок. Тому кількість вимірювань одного сенсора дорівнює **72 × 2 + 1 = 145**, а всієї мережі — **145 × 8 = 1160**. Між першою та останньою мітками проходить рівно 72 години.

### Структура проєкту

```text
Python_Lab4_Dyachenko/
├── README.md
├── .gitignore
├── Python_Lab4_Dyachenko.slnx
├── Python_Lab4_Dyachenko.pyproj
├── lab_04_main.py
├── lab_04_plot_results.py
├── config.ini
├── requirements.txt
├── sim_results.png
├── simulation_summary.json
├── plot_console.log
└── sensor_data/
    ├── manifest.json
    ├── sensor_<id>.csv  (4 файли)
    └── sensor_<id>.json (4 файли)
```

`sensor_data/`, вимірювання, `manifest.json` і графік створено під час запуску програми. `simulation_summary.json` містить підсумок перевірки збережених даних. Усі файли надано окремо, без архівування.

### Реалізація механізмів ООП

| Механізм | Реалізація |
| --- | --- |
| Dataclass | `SensorReading`: час, температура, вологість, тиск і ознака тривоги |
| Singleton | `Environment.__new__()` повертає єдиний екземпляр середовища |
| Абстракція | `AbstractSensor` і `SaveStrategy` успадковують `ABC` та оголошують абстрактні методи |
| Інкапсуляція | `_id`, `_name`, `_lat`, `_lon`; властивості `id`, `name`, `coordinates` без setter |
| Успадкування | `StandardClimateSensor(AbstractSensor)`, `SmartAlertSensor(StandardClimateSensor)` |
| Поліморфізм | `simulate()` викликає `read()` та `save()` без перевірки типу сенсора |
| Перевикористання | `SmartAlertSensor.read()` викликає `super().read()` |
| Strategy | Сенсор делегує запис переданому об'єкту `SaveStrategy` |
| Фабричний підхід | `type` обирає клас сенсора, `storage` — клас стратегії |
| Магічні методи | `__new__`, `__str__`, `__repr__` |
| Об'єктні шляхи | `Path` створює каталоги і формує шляхи до CSV, JSON та рисунка |

Анотації типів у dataclass документують типи полів, але самі по собі не забезпечують перевірку під час виконання. Значення конфігурації перевіряються окремо. Префікс `_` позначає внутрішні атрибути за домовленістю Python; властивості захищають від звичайного присвоєння `sensor.id = ...`, `sensor.name = ...` та `sensor.coordinates = ...`.

### Модель середовища

Температура описується сумою двох гармонік з максимумом приблизно о 15:00. Вологість має окремий фазовий зсув з максимумом близько 05:00. Тиск містить слабку півдобову хвилю. Випадкові відхилення утворюються процесами AR(1):

```text
temperature_drift = 0.90 * temperature_drift + N(0, 0.4)
humidity_drift    = 0.85 * humidity_drift    + N(0, 1.2)
pressure_drift    = 0.98 * pressure_drift    + N(0, 5.0)
```

Середовище оновлюється **один раз на часовий крок**. Повторні запити сенсорів для тієї ж мітки повертають спільний збережений стан. Це запобігає зміні погодного стану залежно від кількості сенсорів. До спільного стану кожен сенсор додає невеликий власний шум вимірювання. Вологість обмежується інтервалом 0–100 %. Координати зберігаються як атрибути сенсорів; окрему просторову модель погоди не реалізовано.

Використовується `seed = 20`: числові ряди відтворюються для незмінних параметрів у перевіреному середовищі Python. Ідентифікатори створюються через `secrets.token_hex(4)`, тому назви файлів між запусками змінюються. Файл `manifest.json` указує тільки файли поточного успішного запуску; графіки не змішують їх із файлами попередніх запусків.

## 2. Алгоритми роботи програми

### 2.1. Загальний алгоритм

```mermaid
graph TD
    A([Початок]) --> B[Зчитування та перевірка config.ini]
    B --> C{Конфігурація коректна?}
    C -- Ні --> X[/Повідомлення про помилку/]
    C -- Так --> D[Створення спільного Environment]
    D --> E[Для кожного розділу sensor: вибір класу та стратегії]
    E --> F[Створення сенсора та окремого CSV або JSON]
    F --> G[simulate: цикл від початку до кінця з кроком 30 хв]
    G --> H[Поліморфний виклик read для кожного сенсора]
    H --> I[Отримання спільного стану та додавання шуму]
    I --> J[SmartAlertSensor перевіряє температурну тривогу]
    J --> K[Поліморфний save делегує запис стратегії]
    K --> L{Є наступний крок?}
    L -- Так --> G
    L -- Ні --> M[Запис manifest.json]
    M --> N[/Повідомлення про завершення/]
    N --> O([Кінець])
    X --> O
```

### 2.2. Strategy та ієрархія сенсорів

```mermaid
classDiagram
    class SensorReading {
        timestamp: str
        temperature: float
        humidity: int
        pressure: int
        alert: bool
    }
    class Environment {
        __new__()
        get_conditions()
    }
    class AbstractSensor {
        <<abstract>>
        id: str
        name: str
        coordinates: tuple
        read()
        save()
        _init_csv()
    }
    class StandardClimateSensor {
        read()
        save()
        _init_csv()
    }
    class SmartAlertSensor {
        read()
        save()
        _init_csv()
    }
    class SaveStrategy {
        <<abstract>>
        initialize()
        save()
    }
    class CsvSaveStrategy {
        initialize()
        save()
    }
    class JsonSaveStrategy {
        initialize()
        save()
    }
    AbstractSensor <|-- StandardClimateSensor
    StandardClimateSensor <|-- SmartAlertSensor
    SaveStrategy <|-- CsvSaveStrategy
    SaveStrategy <|-- JsonSaveStrategy
    AbstractSensor --> Environment
    AbstractSensor --> SaveStrategy
    StandardClimateSensor ..> SensorReading
```

Назву `_init_csv()` збережено з шаблону абстрактного інтерфейсу. У варіанті зі Strategy цей метод ініціалізує обраний формат через `strategy.initialize()`, тобто може створювати і CSV, і JSON. Жоден клас сенсора сам не виконує запис через `csv.writer` або `json.dump`: ці операції містяться у відповідних стратегіях.

### 2.3. Візуалізація

Скрипт `lab_04_plot_results.py` зчитує список сенсорів із `manifest.json`, завантажує CSV та JSON, приводить значення до спільного представлення й будує три графіки. У CSV тривога записується як `YES`/`NO`, а у JSON — як `true`/`false`. Обидва представлення розпізнаються під час читання. Температурні точки з тривогою позначаються червоними хрестиками.

## 3. Код програми та конфігурація

### 3.1. Файл `config.ini`

```ini
[environment]
base_temperature = 11.0
base_humidity = 85
base_pressure = 98500

[simulation]
# Варіант 20: 72 години, 2 записи на годину; обидві крайні мітки включено.
start = 2026-11-20T00:00
end = 2026-11-23T00:00
frequency = 2
seed = 20

[sensor1]
name = LivingRoom
lat = 49.9901
lon = 36.2301
type = standard
storage = csv

[sensor2]
name = Kitchen
lat = 49.9902
lon = 36.2302
type = smart
storage = csv

[sensor3]
name = Bedroom
lat = 49.9903
lon = 36.2303
type = standard
storage = json

[sensor4]
name = Bathroom
lat = 49.9904
lon = 36.2304
type = smart
storage = json

[sensor5]
name = Balcony
lat = 49.9905
lon = 36.2305
type = standard
storage = csv

[sensor6]
name = ServerRoom
lat = 49.9906
lon = 36.2306
type = smart
storage = json

[sensor7]
name = Garage
lat = 49.9907
lon = 36.2307
type = standard
storage = json

[sensor8]
name = Greenhouse
lat = 49.9908
lon = 36.2308
type = smart
storage = csv
```

### 3.2. Файл `requirements.txt`

```text
matplotlib>=3.5
```

### 3.3. Файл `lab_04_main.py`

```python
"""Лабораторна робота №4. Варіант 20: симулятор та патерн Strategy."""

import argparse
import configparser
import csv
import json
import math
import random
import secrets
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


@dataclass
class SensorReading:
    """Структура одного вимірювання кліматичних показників."""
    timestamp: str
    temperature: float
    humidity: int
    pressure: int
    alert: bool = False


class Environment:
    """Спільне середовище: Singleton, добові хвилі та інерційний шум AR(1)."""
    _instance = None

    def __new__(cls, base_temp=11.0, base_hum=85, base_pres=98500, seed=20):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, base_temp=11.0, base_hum=85, base_pres=98500, seed=20):
        if getattr(self, "_initialized", False):
            return
        if not all(math.isfinite(value) for value in (base_temp, base_hum, base_pres)):
            raise ValueError("базові показники повинні бути скінченними числами.")
        if not 0 <= base_hum <= 100 or base_pres <= 0:
            raise ValueError("вологість повинна бути в межах 0..100, а тиск — додатним.")
        self.base_temp = float(base_temp)
        self.base_hum = int(base_hum)
        self.base_pres = int(base_pres)
        self._rng = random.Random(seed)
        self._t_drift = self._h_drift = self._p_drift = 0.0
        self._timestamp = None
        self._conditions = None
        self._initialized = True

    def get_conditions(self, timestamp: datetime) -> tuple[float, int, int]:
        """Оновлює середовище один раз для кожного кроку, спільно для всіх сенсорів."""
        if timestamp == self._timestamp:
            return self._conditions
        if self._timestamp is not None and timestamp < self._timestamp:
            raise ValueError("час моделювання не може рухатися назад.")
        hour = timestamp.hour + timestamp.minute / 60 + timestamp.second / 3600
        self._t_drift = 0.90 * self._t_drift + self._rng.gauss(0, 0.4)
        self._h_drift = 0.85 * self._h_drift + self._rng.gauss(0, 1.2)
        self._p_drift = max(-1500, min(1500, 0.98 * self._p_drift + self._rng.gauss(0, 5)))
        t_wave = 6 * (0.85 * math.cos(2 * math.pi * (hour - 15) / 24)
                      + 0.15 * math.cos(2 * math.pi * (hour - 15) / 12))
        h_wave = 15 * math.cos(2 * math.pi * (hour - 5) / 24)
        p_wave = 30 * math.cos(2 * math.pi * hour / 12)
        self._conditions = (
            round(self.base_temp + t_wave + self._t_drift, 1),
            int(max(0, min(100, self.base_hum + h_wave + self._h_drift))),
            int(self.base_pres + p_wave + self._p_drift),
        )
        self._timestamp = timestamp
        return self._conditions


class SaveStrategy(ABC):
    """Абстрактна стратегія збереження, незалежна від типу сенсора."""
    extension: str

    @abstractmethod
    def initialize(self, filepath: Path, fields: list[str]) -> None:
        """Створює файл і запам'ятовує перелік полів."""

    @abstractmethod
    def save(self, reading: SensorReading) -> None:
        """Зберігає одне вимірювання."""


class CsvSaveStrategy(SaveStrategy):
    """Записує заголовок та додає вимірювання до CSV."""
    extension = ".csv"

    def initialize(self, filepath: Path, fields: list[str]) -> None:
        self.filepath, self.fields = filepath, fields
        with filepath.open("x", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=fields).writeheader()

    def save(self, reading: SensorReading) -> None:
        data = asdict(reading)
        record = {field: data[field] for field in self.fields}
        if "alert" in record:
            record["alert"] = "YES" if reading.alert else "NO"
        with self.filepath.open("a", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=self.fields).writerow(record)


class JsonSaveStrategy(SaveStrategy):
    """Зберігає вимірювання як JSON-масив; alert має логічний тип."""
    extension = ".json"

    def initialize(self, filepath: Path, fields: list[str]) -> None:
        self.filepath, self.fields = filepath, fields
        self._records = []
        with filepath.open("x", encoding="utf-8") as file:
            file.write("[]\n")

    def save(self, reading: SensorReading) -> None:
        record = asdict(reading)
        self._records.append({field: record[field] for field in self.fields})
        with self.filepath.open("w", encoding="utf-8") as file:
            json.dump(self._records, file, ensure_ascii=False, indent=4, allow_nan=False)
            file.write("\n")


class AbstractSensor(ABC):
    """Контракт сенсора та властивості, доступні лише для читання."""

    def __init__(self, lat: float, lon: float, strategy: SaveStrategy,
                 name: str | None = None, env: Environment | None = None,
                 output_dir: Path = BASE_DIR / "sensor_data", seed: int = 20):
        if not math.isfinite(lat) or not math.isfinite(lon) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("неправильні географічні координати сенсора.")
        self._id = secrets.token_hex(4)
        self._name = name or f"Sensor-{self._id}"
        self._lat, self._lon = float(lat), float(lon)
        self.env = env if env is not None else Environment()
        self.strategy = strategy
        self._rng = random.Random(f"{seed}:{self.name}:{self.coordinates}")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.filepath = self.output_dir / f"sensor_{self.id}{strategy.extension}"
        self._init_csv()

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def coordinates(self) -> tuple[float, float]:
        return self._lat, self._lon

    @abstractmethod
    def _init_csv(self) -> None:
        """Історична назва з шаблону: ініціалізація CSV або JSON через стратегію."""

    @abstractmethod
    def read(self, timestamp: datetime) -> SensorReading:
        """Повертає одне вимірювання."""

    @abstractmethod
    def save(self, reading: SensorReading) -> None:
        """Передає вимірювання стратегії збереження."""

    def __str__(self) -> str:
        return f"Сенсор '{self.name}' {self.coordinates}, формат {self.strategy.extension[1:].upper()}"

    def __repr__(self) -> str:
        return f"<{type(self).__name__} id={self.id} name={self.name}>"


class StandardClimateSensor(AbstractSensor):
    """Стандартний сенсор із невеликим власним шумом вимірювання."""

    def _init_csv(self) -> None:
        self.strategy.initialize(self.filepath, ["timestamp", "temperature", "humidity", "pressure"])

    def read(self, timestamp: datetime) -> SensorReading:
        temp, hum, pres = self.env.get_conditions(timestamp)
        return SensorReading(
            timestamp.isoformat(timespec="minutes"),
            round(temp + self._rng.gauss(0, 0.2), 1),
            int(max(0, min(100, hum + self._rng.gauss(0, 0.7)))),
            int(pres + self._rng.gauss(0, 2)),
        )

    def save(self, reading: SensorReading) -> None:
        self.strategy.save(reading)


class SmartAlertSensor(StandardClimateSensor):
    """Додає температурні тривоги та колонку alert незалежно від формату файлу."""

    def _init_csv(self) -> None:
        self.strategy.initialize(self.filepath, ["timestamp", "temperature", "humidity", "pressure", "alert"])

    def read(self, timestamp: datetime) -> SensorReading:
        reading = super().read(timestamp)
        reading.alert = reading.temperature < 18 or reading.temperature > 26
        return reading

    def save(self, reading: SensorReading) -> None:
        self.strategy.save(reading)


def simulate(sensors: list[AbstractSensor], start_dt: datetime,
             end_dt: datetime, step: timedelta) -> int:
    """Поліморфний цикл; обидві крайні часові мітки включено."""
    if end_dt < start_dt or step <= timedelta(0) or not sensors:
        raise ValueError("перевірте часовий інтервал, крок та наявність сенсорів.")
    print("\nЗапуск симуляції...")
    current, steps = start_dt, 0
    while current <= end_dt:
        for sensor in sensors:
            reading = sensor.read(current)
            sensor.save(reading)
        current += step
        steps += 1
    print(f"Симуляція завершена. Виконано {steps} кроків.")
    return steps


def read_config(filename: Path) -> tuple:
    """Перевіряє всю конфігурацію перед створенням файлів сенсорів."""
    config = configparser.ConfigParser(interpolation=None)
    with filename.open(encoding="utf-8-sig") as file:
        config.read_file(file)
    base = (config.getfloat("environment", "base_temperature"),
            config.getint("environment", "base_humidity"),
            config.getint("environment", "base_pressure"))
    if not all(math.isfinite(value) for value in base) or not 0 <= base[1] <= 100 or base[2] <= 0:
        raise ValueError("неправильні базові показники середовища.")
    start = datetime.fromisoformat(config.get("simulation", "start"))
    end = datetime.fromisoformat(config.get("simulation", "end"))
    frequency = config.getint("simulation", "frequency")
    if start.tzinfo is not None or end.tzinfo is not None:
        raise ValueError("час моделювання задається без часового поясу.")
    if start.second or start.microsecond or end.second or end.microsecond:
        raise ValueError("час моделювання задається з точністю до хвилин.")
    if end < start or frequency <= 0 or 60 % frequency:
        raise ValueError("кінець має бути не раніше початку, а частота — додатним дільником 60.")
    seed = config.getint("simulation", "seed", fallback=20)
    specifications = []
    for section in config.sections():
        if section in {"environment", "simulation"}:
            continue
        if not section.startswith("sensor"):
            raise ValueError(f"невідомий розділ конфігурації: {section}.")
        kind = config.get(section, "type").strip().lower()
        storage = config.get(section, "storage").strip().lower()
        lat, lon = config.getfloat(section, "lat"), config.getfloat(section, "lon")
        if kind not in {"standard", "smart"} or storage not in {"csv", "json"}:
            raise ValueError(f"{section}: очікується type=standard/smart і storage=csv/json.")
        if not math.isfinite(lat) or not math.isfinite(lon) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f"{section}: неправильні координати.")
        specifications.append((config.get(section, "name"), lat, lon, kind, storage))
    if not specifications:
        raise ValueError("у конфігурації немає сенсорів.")
    return base, start, end, timedelta(minutes=60 // frequency), seed, specifications


def main() -> int:
    parser = argparse.ArgumentParser(description="Симулятор розумного будинку — варіант 20")
    parser.add_argument("--config", type=Path, default=BASE_DIR / "config.ini")
    parser.add_argument("--output-dir", type=Path, default=BASE_DIR / "sensor_data")
    args = parser.parse_args()
    try:
        base, start, end, step, seed, specifications = read_config(args.config)
        env = Environment(*base, seed=seed)
        sensors = []
        manifest = []
        print("=== Об'єктно-орієнтований симулятор сенсорів. Варіант 20 ===")
        print("\nІніціалізація сенсорів:")
        for name, lat, lon, kind, storage in specifications:
            # Фабрика незалежно обирає тип сенсора та стратегію збереження.
            strategy = CsvSaveStrategy() if storage == "csv" else JsonSaveStrategy()
            sensor_class = SmartAlertSensor if kind == "smart" else StandardClimateSensor
            sensor = sensor_class(lat, lon, strategy, name, env, args.output_dir, seed)
            sensors.append(sensor)
            manifest.append({"id": sensor.id, "name": sensor.name, "type": kind,
                             "storage": storage, "file": sensor.filepath.name})
            print(f"Створено: {sensor!r} -> {sensor}")
        print(f"\nУсього сенсорів у пулі: {len(sensors)}")
        steps = simulate(sensors, start, end, step)
        # Графіки беруть лише поточний запуск; попередні файли не видаляються.
        metadata = {"start": start.isoformat(timespec="minutes"),
                    "end": end.isoformat(timespec="minutes"), "steps": steps,
                    "seed": seed, "sensors": manifest}
        with (args.output_dir / "manifest.json").open("w", encoding="utf-8") as file:
            json.dump(metadata, file, ensure_ascii=False, indent=4)
        print(f"\nЗбережено {steps * len(sensors)} вимірювань у {len(sensors)} файлах.")
        print(f"Список файлів поточного запуску: {args.output_dir.name}/manifest.json")
    except (OSError, ValueError, configparser.Error) as error:
        print(f"Помилка: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### 3.4. Файл `lab_04_plot_results.py`

```python
"""Графіки CSV та JSON сенсорів; температурні тривоги позначено хрестиками."""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def load_results(data_dir: Path) -> dict:
    """Зчитує обидва формати, використовуючи список файлів поточного запуску."""
    manifest_path = data_dir / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = [(data_dir / item["file"], item["name"]) for item in manifest["sensors"]]
    else:
        files = [(path, path.stem) for path in sorted(data_dir.glob("sensor_*.*"))
                 if path.suffix in {".csv", ".json"}]
    if not files:
        raise ValueError("немає файлів сенсорів для побудови графіків.")

    result = {}
    for path, name in files:
        if path.suffix == ".csv":
            with path.open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
        elif path.suffix == ".json":
            rows = json.loads(path.read_text(encoding="utf-8"))
        else:
            raise ValueError(f"непідтримуваний формат: {path.name}.")
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{path.name}: очікується непорожній список вимірювань.")
        points = []
        for row in rows:
            moment = datetime.fromisoformat(row["timestamp"])
            values = [float(row[field]) for field in ("temperature", "humidity", "pressure")]
            if not all(math.isfinite(value) for value in values):
                raise ValueError(f"{path.name}: показники повинні бути скінченними.")
            alert = row.get("alert", False)
            if alert not in (True, False, "YES", "NO"):
                raise ValueError(f"{path.name}: неправильне значення alert.")
            points.append((moment, *values, alert in (True, "YES")))
        if any(points[i][0] <= points[i - 1][0] for i in range(1, len(points))):
            raise ValueError(f"{path.name}: порушений порядок часу.")
        result[path.stem] = {"name": name, "points": points}
    return result


def plot_results(data_dir: Path, output: Path, show: bool = False) -> dict:
    """Будує три графіки та зберігає власний рисунок результатів моделювання."""
    import matplotlib
    if not show:
        matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    sensor_data = load_results(data_dir)
    fig, axes = plt.subplots(3, 1, figsize=(15, 10), sharex=True)
    titles = ["Температура, °C", "Вологість, %", "Атмосферний тиск, Па"]
    alert_label_added = False
    for sensor in sensor_data.values():
        points = sensor["points"]
        times = [point[0] for point in points]
        for index, ax in enumerate(axes, start=1):
            ax.plot(times, [point[index] for point in points], label=sensor["name"],
                    linewidth=1.1, alpha=0.75)
        alerts = [point for point in points if point[4]]
        if alerts:
            axes[0].scatter([p[0] for p in alerts], [p[1] for p in alerts],
                            color="red", marker="x", s=13, linewidths=0.7,
                            alpha=0.5, zorder=5,
                            label="Тривога SmartAlert" if not alert_label_added else None)
            alert_label_added = True
    for ax, title in zip(axes, titles):
        ax.set_title(title)
        ax.grid(True, alpha=0.4)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    axes[-1].xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d.%m\n%H:%M"))
    axes[-1].set_xlabel("Час моделювання")
    fig.suptitle("Варіант 20: 8 сенсорів • 72 години • крок 30 хвилин", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(output, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)
    return sensor_data


def main() -> int:
    parser = argparse.ArgumentParser(description="Графіки результатів симуляції CSV та JSON")
    parser.add_argument("--data-dir", type=Path, default=BASE_DIR / "sensor_data")
    parser.add_argument("--output", type=Path, default=BASE_DIR / "sim_results.png")
    parser.add_argument("--show", action="store_true", help="також відкрити вікно графіків")
    args = parser.parse_args()
    try:
        sensors = plot_results(args.data_dir, args.output, args.show)
        print(f"Побудовано графіки для {len(sensors)} сенсорів (CSV та JSON).")
        print(f"Зображення збережено: {args.output.name}")
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        print(f"Помилка: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 4. Запуск та результати перевірки

### Налаштування середовища

Потрібен Python 3.10 або новіший. Симулятор використовує стандартну бібліотеку; для графіків потрібен `matplotlib`. У каталозі проєкту створити віртуальне середовище і встановити залежності. У PowerShell можна запускати його інтерпретатор без окремої активації:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe lab_04_main.py
.\.venv\Scripts\python.exe lab_04_plot_results.py
```

Перша програма створює вимірювання, друга зберігає `sim_results.png`. Для додаткового відкриття вікна графіків:

```powershell
.\.venv\Scripts\python.exe lab_04_plot_results.py --show
```

Іншу конфігурацію або каталог результатів можна задати явно:

```console
python lab_04_main.py --config config.ini --output-dir sensor_data
python lab_04_plot_results.py --data-dir sensor_data --output sim_results.png
```

Без аргументів шляхи визначаються від каталогу скрипта. Для перегляду звіту у VS Code використовується `Ctrl+Shift+V`. Також додано файли проєкту Visual Studio; потрібна підтримка Python і формату `.slnx`.

### Тест 1: повне моделювання варіанта 20

Перевірку виконано на Python 3.12.10 з matplotlib 3.11.2. Фрагмент фактичного консольного виводу:

```text
Усього сенсорів у пулі: 8

Запуск симуляції...
Симуляція завершена. Виконано 145 кроків.

Збережено 1160 вимірювань у 8 файлах.
Список файлів поточного запуску: sensor_data/manifest.json
```

Підсумок, отриманий перевіркою збережених файлів:

| Сенсор | Тип | Формат | Кількість записів | Мін. T, °C | Макс. T, °C | Кількість тривог |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| LivingRoom | standard | CSV | 145 | 6.9 | 19.1 | 0 |
| Kitchen | smart | CSV | 145 | 6.8 | 18.9 | 137 |
| Bedroom | standard | JSON | 145 | 6.8 | 18.9 | 0 |
| Bathroom | smart | JSON | 145 | 6.8 | 18.8 | 138 |
| Balcony | standard | CSV | 145 | 6.7 | 19.2 | 0 |
| ServerRoom | smart | JSON | 145 | 6.7 | 18.9 | 138 |
| Garage | standard | JSON | 145 | 6.8 | 19.1 | 0 |
| Greenhouse | smart | CSV | 145 | 6.8 | 18.9 | 139 |

Перша часова мітка всіх файлів — `2026-11-20T00:00`, остання — `2026-11-23T00:00`. Різниця між сусідніми мітками становить 30 хвилин. Усі 1160 вимірювань містять вологість у межах 0–100 % та додатний тиск.

### Тест 2: перевірка форматів CSV та JSON

Для порівняння наведено перші два записи розумних сенсорів із поточного запуску. Сенсори мають власний шум, тому їхні показники можуть трохи відрізнятися.

**`sensor_385677ee.csv`:**

```csv
timestamp,temperature,humidity,pressure,alert
2026-11-20T00:00,8.2,86,98526,YES
2026-11-20T00:30,6.9,89,98538,YES
```

**`sensor_edb494bf.json` — початок масиву:**

```json
[
    {
        "timestamp": "2026-11-20T00:00",
        "temperature": 7.6,
        "humidity": 88,
        "pressure": 98530,
        "alert": true
    },
    {
        "timestamp": "2026-11-20T00:30",
        "temperature": 7.0,
        "humidity": 90,
        "pressure": 98537,
        "alert": true
    }
]
```

Окремо перевірено обидві стратегії на одному контрольному наборі з двох однакових `SensorReading`, включно з від'ємною температурою та обома значеннями тривоги. Після приведення типів CSV і JSON містять однакові дані. Формат збереження не змінює логіку вимірювання.

### Тест 3: температурні тривоги

У шаблоні нормальним вважається інтервал **18–26 °C включно**. Він збережений для завдання D. При температурі 17.9 °C і 26.1 °C `alert=True`, а при 18.0 °C і 26.0 °C — `False`. Ці чотири граничні випадки перевірено окремо з контрольованим станом середовища та без шуму.

Базова температура варіанта 20 дорівнює 11 °C, тому більшість точок розумних сенсорів мають тривогу через низьку температуру. Це очікуваний результат налаштувань. Назва «аномалія» у цьому контексті означає вихід за фіксовану межу комфорту, а не помилку генерації.

### Тест 4: графіки поточного запуску

Фактичний вивід скрипта побудови:

```text
Побудовано графіки для 8 сенсорів (CSV та JSON).
Зображення збережено: sim_results.png
```

![Результати моделювання варіанта 20](sim_results.png)

На рисунку зображено три добові цикли температури й вологості та слабші коливання тиску. Траєкторії сенсорів близькі, оскільки вони вимірюють спільне середовище; відмінності спричинені індивідуальним шумом. У ранкові години вологість наближається до 100 %, що узгоджується з високим базовим значенням 85 %. Червоні хрестики показують лише тривоги розумних сенсорів.

Цей рисунок побудовано за власними згенерованими файлами варіанта 20. Зображення з методичних вказівок використано як приклад оформлення.

### Тести 5–7: помилкові налаштування

**Тест 5: Нульова частота.**

```text
Помилка: кінець має бути не раніше початку, а частота — додатним дільником 60.
```

**Тест 6: Неправильна стратегія.**

```text
Помилка: sensor1: очікується type=standard/smart і storage=csv/json.
```

**Тест 7: Вологість понад 100.**

```text
Помилка: неправильні базові показники середовища.
```

У кожному випадку програма завершується з кодом 1 і не створює файлів сенсорів. Помилкові конфігурації перевірялися окремо; основний `config.ini` залишився коректним.

### Результати автоматичної перевірки

Успішно виконано **105 перевірок**:

- відповідність усіх параметрів варіанту 20;
- єдиний екземпляр `Environment` та спільний стан для однієї часової мітки;
- неможливість створити екземпляр абстрактних класів;
- властивості сенсорів без setter і робота `__str__`/`__repr__`;
- усі чотири комбінації: standard/smart × CSV/JSON;
- структура `SensorReading`, поля форматів та тип ознаки тривоги;
- еквівалентність даних двох стратегій і чотири граничні випадки тривог;
- неправильні частота, тип сенсора, стратегія, період, вологість, координати та INI;
- 145 записів у кожному файлі, кінцеві мітки та крок 30 хвилин;
- допустима вологість і правильність усіх ознак тривоги;
- зчитування обох форматів та успішне збереження графіка.

Графік візуально переглянуто. Конфігурацію Visual Studio перевірено на правильність XML і наявність зазначених файлів; запуск через інтерфейс Visual Studio окремо не перевірявся.

## 5. Висновки

Під час виконання лабораторної роботи розроблено об'єктно-орієнтований симулятор кліматичних сенсорів системи «розумний будинок» за варіантом 20. Виконано моделювання роботи восьми сенсорів протягом 72 годин із кроком 30 хвилин. Отримано 1160 вимірювань та побудовано графіки температури, вологості й тиску.

Використано dataclass для структури показів, Singleton для спільного середовища, абстрактні класи для визначення інтерфейсів, властивості для інкапсуляції, успадкування та поліморфізм для реалізації різних типів сенсорів. Через `super().read()` розумний сенсор повторно використовує базове зчитування та додає перевірку температурних тривог.

Індивідуальне архітектурне завдання D виконано за допомогою патерну Strategy: логіка запису розміщена в `CsvSaveStrategy` та `JsonSaveStrategy`, а сенсор отримує потрібну стратегію через конструктор. Це дозволяє незалежно обирати поведінку сенсора і формат даних та додавати інші формати без зміни вимірювальної логіки.

Для навчального обсягу 145 записів на сенсор JSON зберігається як масив із перезаписом після кожного вимірювання. Це просте рішення, але для великого потоку потребувало б буферизації або іншого способу запису. Singleton зручний для одного спільного середовища, проте зберігає глобальний стан у межах процесу; незалежні запуски симуляції виконуються окремими запусками програми.

Застосовано стандартні бібліотеки `abc`, `dataclasses`, `csv`, `json`, `configparser`, `math`, `random`, `secrets`, `datetime`, `pathlib`, `argparse` та бібліотеку `matplotlib`. Мету роботи досягнуто: засвоєно основні механізми ООП і практичне застосування патернів під час організації програми моделювання.
