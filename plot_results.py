"""Resume o CSV do benchmark e gera os graficos do trabalho."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from benchmark import percentile


SUMMARY_FIELDS = (
    "clients",
    "successful_requests",
    "errors",
    "mean_latency_ms",
    "median_latency_ms",
    "p95_latency_ms",
    "p99_latency_ms",
    "stddev_latency_ms",
    "min_latency_ms",
    "max_latency_ms",
    "mean_throughput_req_s",
)


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(
            f"Arquivo nao encontrado: {path}. Execute benchmark.py primeiro."
        )
    with path.open("r", newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    if not rows:
        raise ValueError(f"O arquivo {path} nao contem medicoes.")
    return rows


def summarize(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    by_clients: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_clients[int(row["clients"])].append(row)

    summary: list[dict[str, Any]] = []
    for clients in sorted(by_clients):
        group = by_clients[clients]
        latencies = [
            float(row["latency_ms"])
            for row in group
            if row["success"].lower() == "true" and row["latency_ms"]
        ]
        errors = sum(row["success"].lower() != "true" for row in group)
        if not latencies:
            raise ValueError(f"Nao ha requisicoes bem-sucedidas para {clients} clientes.")

        runs: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in group:
            runs[row["run_id"]].append(row)
        throughputs = []
        for run_rows in runs.values():
            successful = sum(
                row["success"].lower() == "true" for row in run_rows
            )
            duration = float(run_rows[0]["run_duration_s"])
            if duration > 0:
                throughputs.append(successful / duration)

        summary.append(
            {
                "clients": clients,
                "successful_requests": len(latencies),
                "errors": errors,
                "mean_latency_ms": statistics.fmean(latencies),
                "median_latency_ms": statistics.median(latencies),
                "p95_latency_ms": percentile(latencies, 95),
                "p99_latency_ms": percentile(latencies, 99),
                "stddev_latency_ms": (
                    statistics.stdev(latencies) if len(latencies) > 1 else 0.0
                ),
                "min_latency_ms": min(latencies),
                "max_latency_ms": max(latencies),
                "mean_throughput_req_s": (
                    statistics.fmean(throughputs) if throughputs else math.nan
                ),
            }
        )
    return summary


def write_summary(path: Path, summary: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for item in summary:
            writer.writerow(
                {
                    key: f"{value:.6f}" if isinstance(value, float) else value
                    for key, value in item.items()
                }
            )


def create_figure(path: Path, summary: list[dict[str, Any]]) -> None:
    clients = [item["clients"] for item in summary]
    medians = [item["median_latency_ms"] for item in summary]
    p95_values = [item["p95_latency_ms"] for item in summary]
    throughputs = [item["mean_throughput_req_s"] for item in summary]
    x_positions = list(range(len(clients)))

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    figure, (latency_axis, throughput_axis) = plt.subplots(
        1, 2, figsize=(12, 5.2), facecolor="#f7f8fa"
    )
    for axis in (latency_axis, throughput_axis):
        axis.set_facecolor("white")
        axis.grid(axis="y", color="#d9dee7", linewidth=0.8, alpha=0.8)
        axis.set_xticks(x_positions)
        axis.set_xticklabels(clients)
        axis.set_xlabel("Clientes simult\u00e2neos")

    latency_axis.plot(
        x_positions,
        medians,
        marker="o",
        linewidth=2.2,
        color="#1368ce",
        label="Mediana",
    )
    latency_axis.plot(
        x_positions,
        p95_values,
        marker="s",
        linewidth=2.2,
        color="#e4572e",
        label="Percentil 95",
    )
    latency_axis.fill_between(
        x_positions, medians, p95_values, color="#e4572e", alpha=0.10
    )
    latency_axis.set_title("Lat\u00eancia por concorr\u00eancia")
    latency_axis.set_ylabel("Tempo de resposta (ms)")
    latency_axis.set_ylim(bottom=0)
    latency_axis.legend(frameon=False)

    throughput_axis.plot(
        x_positions,
        throughputs,
        marker="o",
        linewidth=2.2,
        color="#16865b",
    )
    throughput_axis.set_title("Throughput por concorr\u00eancia")
    throughput_axis.set_ylabel("Requisi\u00e7\u00f5es por segundo")
    throughput_axis.set_ylim(bottom=0)

    figure.suptitle(
        "Desempenho do servidor TCP em Python",
        fontsize=15,
        fontweight="bold",
    )
    figure.tight_layout(rect=(0, 0, 1, 0.93))
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera resumo e grafico a partir do CSV do benchmark."
    )
    parser.add_argument(
        "--input", type=Path, default=Path("results/raw_results.csv")
    )
    parser.add_argument(
        "--summary", type=Path, default=Path("results/summary.csv")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("results/benchmark.png")
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_rows(args.input)
    summary = summarize(rows)
    write_summary(args.summary, summary)
    create_figure(args.output, summary)
    print(f"Resumo salvo em: {args.summary.resolve()}")
    print(f"Grafico salvo em: {args.output.resolve()}")


if __name__ == "__main__":
    main()
