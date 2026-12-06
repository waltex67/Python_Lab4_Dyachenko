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
