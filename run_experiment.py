"""Executa servidor, benchmark e graficos com um unico comando."""

from __future__ import annotations

import argparse
import socket
import subprocess
import sys
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent


def wait_for_server(
    host: str,
    port: int,
    process: subprocess.Popen[bytes],
    timeout: float = 10.0,
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"O servidor terminou antes de iniciar (codigo {process.returncode})."
            )
        try:
            with socket.create_connection((host, port), timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"O servidor nao respondeu em {host}:{port}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa automaticamente todo o experimento TCP."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--delay-ms", type=float, default=0.0)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Executa uma validacao curta da instalacao.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    server_command = [
        sys.executable,
        str(PROJECT_DIR / "server.py"),
        "--host",
        args.host,
        "--port",
        str(args.port),
        "--delay-ms",
        str(args.delay_ms),
    ]
    benchmark_command = [
        sys.executable,
        str(PROJECT_DIR / "benchmark.py"),
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    if args.quick:
        benchmark_command.extend(
            [
                "--clients",
                "1,2,5,10",
                "--requests",
                "50",
                "--warmup",
                "5",
                "--repeats",
                "2",
                "--cooldown",
                "0.1",
            ]
        )

    print("Iniciando o servidor do experimento...", flush=True)
    server_process = subprocess.Popen(server_command, cwd=PROJECT_DIR)
    completed = False
    try:
        wait_for_server(args.host, args.port, server_process)
        print("Executando o benchmark...", flush=True)
        subprocess.run(benchmark_command, cwd=PROJECT_DIR, check=True)
        print("Gerando o resumo e o grafico...", flush=True)
        subprocess.run(
            [sys.executable, str(PROJECT_DIR / "plot_results.py")],
            cwd=PROJECT_DIR,
            check=True,
        )
        completed = True
    finally:
        if server_process.poll() is None:
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()
                server_process.wait(timeout=5)

    if completed:
        print("Experimento concluido. Consulte a pasta results.", flush=True)


if __name__ == "__main__":
    main()
