"""Executa clientes TCP simultaneos e grava as latencias em CSV."""

from __future__ import annotations

import argparse
import csv
import math
import socket
import statistics
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from protocol import build_frame, receive_message


@dataclass(frozen=True)
class BenchmarkConfig:
    host: str
    port: int
    clients: tuple[int, ...]
    requests_per_client: int
    warmup: int
    payload_size: int
    repeats: int
    timeout: float
    cooldown: float
    output: Path


CSV_FIELDS = (
    "run_id",
    "timestamp_utc",
    "clients",
    "repetition",
    "client_id",
    "request_id",
    "payload_size_bytes",
    "latency_ms",
    "success",
    "error",
    "run_duration_s",
)


def percentile(values: list[float], percent: float) -> float:
    """Calcula percentil com interpolacao linear."""
    if not values:
        return math.nan
    ordered = sorted(values)
    position = (len(ordered) - 1) * percent / 100.0
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def round_trip(sock: socket.socket, frame: bytes, expected_payload: bytes) -> float:
    """Envia uma mensagem, valida a resposta e retorna a latencia em ms."""
    started_ns = time.perf_counter_ns()
    sock.sendall(frame)
    response = receive_message(sock)
    finished_ns = time.perf_counter_ns()
    if response != expected_payload:
        raise ValueError("O servidor devolveu um conteudo diferente do enviado.")
    return (finished_ns - started_ns) / 1_000_000.0


def client_worker(
    *,
    config: BenchmarkConfig,
    client_id: int,
    repetition: int,
    run_id: str,
    ready_barrier: threading.Barrier,
    start_event: threading.Event,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    payload = bytes([65 + (client_id % 26)]) * config.payload_size
    frame = build_frame(payload)

    try:
        with socket.create_connection(
            (config.host, config.port), timeout=config.timeout
        ) as sock:
            sock.settimeout(config.timeout)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

            for _ in range(config.warmup):
                round_trip(sock, frame, payload)

            ready_barrier.wait(timeout=max(30.0, config.timeout * 2))
            if not start_event.wait(timeout=max(30.0, config.timeout * 2)):
                raise TimeoutError("O sinal de inicio do cenario nao foi recebido.")

            for request_id in range(1, config.requests_per_client + 1):
                try:
                    latency_ms = round_trip(sock, frame, payload)
                    rows.append(
                        {
                            "run_id": run_id,
                            "timestamp_utc": "",
                            "clients": "",
                            "repetition": repetition,
                            "client_id": client_id,
                            "request_id": request_id,
                            "payload_size_bytes": config.payload_size,
                            "latency_ms": f"{latency_ms:.6f}",
                            "success": True,
                            "error": "",
                            "run_duration_s": "",
                        }
                    )
                except (OSError, ConnectionError, ValueError) as exc:
                    rows.append(
                        {
                            "run_id": run_id,
                            "timestamp_utc": "",
                            "clients": "",
                            "repetition": repetition,
                            "client_id": client_id,
                            "request_id": request_id,
                            "payload_size_bytes": config.payload_size,
                            "latency_ms": "",
                            "success": False,
                            "error": f"{type(exc).__name__}: {exc}",
                            "run_duration_s": "",
                        }
                    )
                    break
    except BaseException:
        try:
            ready_barrier.abort()
        except threading.BrokenBarrierError:
            pass
        raise

    return rows


def run_scenario(
    config: BenchmarkConfig,
    clients: int,
    repetition: int,
) -> tuple[list[dict[str, Any]], float]:
    run_id = f"c{clients}-r{repetition}"
    ready_barrier = threading.Barrier(clients + 1)
    start_event = threading.Event()
    rows: list[dict[str, Any]] = []

    with ThreadPoolExecutor(
        max_workers=clients, thread_name_prefix=f"client-{clients}"
    ) as executor:
        futures: list[Future[list[dict[str, Any]]]] = [
            executor.submit(
                client_worker,
                config=config,
                client_id=client_id,
                repetition=repetition,
                run_id=run_id,
                ready_barrier=ready_barrier,
                start_event=start_event,
            )
            for client_id in range(1, clients + 1)
        ]

        try:
            ready_barrier.wait(timeout=max(30.0, config.timeout * 2))
        except threading.BrokenBarrierError as exc:
            start_event.set()
            errors = []
            for future in futures:
                try:
                    future.result()
                except BaseException as worker_exc:
                    errors.append(f"{type(worker_exc).__name__}: {worker_exc}")
            detail = "; ".join(errors[:3]) or "erro desconhecido"
            raise RuntimeError(
                f"Os clientes nao ficaram prontos para {run_id}: {detail}"
            ) from exc

        started_ns = time.perf_counter_ns()
        start_event.set()
        for future in futures:
            rows.extend(future.result())
        finished_ns = time.perf_counter_ns()

    duration_s = (finished_ns - started_ns) / 1_000_000_000.0
    timestamp = datetime.now(timezone.utc).isoformat()
    for row in rows:
        row["timestamp_utc"] = timestamp
        row["clients"] = clients
        row["run_duration_s"] = f"{duration_s:.9f}"

    return rows, duration_s


def run_benchmark(config: BenchmarkConfig) -> list[dict[str, Any]]:
    all_rows: list[dict[str, Any]] = []
    total_runs = len(config.clients) * config.repeats
    current_run = 0

    print(
        f"Destino: {config.host}:{config.port} | payload: {config.payload_size} bytes"
    )
    print(
        f"Cenarios: {', '.join(map(str, config.clients))} clientes | "
        f"{config.requests_per_client} requisicoes/cliente | "
        f"{config.repeats} repeticoes"
    )

    for clients in config.clients:
        for repetition in range(1, config.repeats + 1):
            current_run += 1
            print(
                f"[{current_run}/{total_runs}] {clients} cliente(s), "
                f"repeticao {repetition}... ",
                end="",
                flush=True,
            )
            rows, duration_s = run_scenario(config, clients, repetition)
            all_rows.extend(rows)
            latencies = [
                float(row["latency_ms"])
                for row in rows
                if row["success"] is True
            ]
            errors = sum(row["success"] is False for row in rows)
            throughput = len(latencies) / duration_s if duration_s else math.nan
            print(
                f"mediana={statistics.median(latencies):.3f} ms, "
                f"p95={percentile(latencies, 95):.3f} ms, "
                f"throughput={throughput:.1f} req/s, erros={errors}"
            )

            if current_run < total_runs and config.cooldown:
                time.sleep(config.cooldown)

    config.output.parent.mkdir(parents=True, exist_ok=True)
    with config.output.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Resultados brutos salvos em: {config.output.resolve()}")
    return all_rows


def parse_clients(value: str) -> tuple[int, ...]:
    try:
        clients = tuple(dict.fromkeys(int(item.strip()) for item in value.split(",")))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Use inteiros separados por virgula, por exemplo: 1,5,10."
        ) from exc
    if not clients or any(item <= 0 for item in clients):
        raise argparse.ArgumentTypeError(
            "Todos os numeros de clientes devem ser positivos."
        )
    return clients


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Mede a latencia de um servidor TCP com clientes simultaneos."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument(
        "--clients", type=parse_clients, default=parse_clients("1,2,5,10,20,50")
    )
    parser.add_argument(
        "--requests", type=int, default=300, dest="requests_per_client"
    )
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--payload-size", type=int, default=1024)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--cooldown", type=float, default=0.5)
    parser.add_argument(
        "--output", type=Path, default=Path("results/raw_results.csv")
    )
    args = parser.parse_args()

    positive_arguments = {
        "--requests": args.requests_per_client,
        "--payload-size": args.payload_size,
        "--repeats": args.repeats,
        "--timeout": args.timeout,
    }
    for name, value in positive_arguments.items():
        if value <= 0:
            parser.error(f"{name} deve ser positivo.")
    if args.warmup < 0 or args.cooldown < 0:
        parser.error("--warmup e --cooldown nao podem ser negativos.")
    if not 1 <= args.port <= 65535:
        parser.error("--port deve estar entre 1 e 65535.")
    return args


def main() -> None:
    args = parse_args()
    config = BenchmarkConfig(
        host=args.host,
        port=args.port,
        clients=args.clients,
        requests_per_client=args.requests_per_client,
        warmup=args.warmup,
        payload_size=args.payload_size,
        repeats=args.repeats,
        timeout=args.timeout,
        cooldown=args.cooldown,
        output=args.output,
    )
    run_benchmark(config)


if __name__ == "__main__":
    main()
