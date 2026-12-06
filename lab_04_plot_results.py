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
