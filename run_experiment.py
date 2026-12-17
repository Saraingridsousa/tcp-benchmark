"""Executa uma rodada local ou contra o servidor TCP do projeto na LAN."""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import platform
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
LOCAL = "127.0.0.1"
LAB_NETWORKS = tuple(
    ipaddress.ip_network(cidr)
    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
)
PRESETS = {
    "quick": dict(clients=[1, 2, 5, 10], requests=50, warmup=5, repeats=2, cooldown=0.1),
    "full": dict(clients=[1, 2, 5, 10, 20, 50], requests=300, warmup=20, repeats=5, cooldown=0.5),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def lab_ip(value: str) -> str:
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Informe o IPv4 privado do servidor.") from exc
    if not any(address in network for network in LAB_NETWORKS):
        raise argparse.ArgumentTypeError("Use apenas localhost ou IPv4 privado da rede local.")
    return str(address)


def wait_for_server(host: str, port: int, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Não foi possível iniciar o servidor local. Confira se a porta está livre.")
        try:
            with socket.create_connection((host, port), timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"O servidor não respondeu em {host}:{port}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", type=lab_ip, default=LOCAL, help="IPv4 do servidor, exige --remoto se não for localhost.")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--delay-ms", type=float, default=0.0, help="Atraso do servidor local; no remoto, valor declarado para comparação.")
    parser.add_argument("--quick", action="store_true", help="Executa a rodada curta de validação.")
    parser.add_argument("--remoto", action="store_true", help="Usa um servidor do projeto já iniciado; não abre outro servidor.")
    parser.add_argument("--resultados", type=Path, default=PROJECT_DIR / "results", help="Pasta onde criar um novo diretório da rodada.")
    parser.add_argument("--servidor", help="Identificação do computador que hospeda o servidor, sem dados pessoais.")
    parser.add_argument("--conexao", help="Tipo de conexão, por exemplo: Ethernet ou Wi-Fi.")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port deve estar entre 1 e 65535.")
    if not math.isfinite(args.delay_ms) or args.delay_ms < 0:
        parser.error("--delay-ms deve ser finito e não negativo.")
    if not args.remoto and args.host != LOCAL:
        parser.error("Para usar outro IPv4, informe --remoto.")
    if args.remoto and not args.servidor:
        parser.error("Informe --servidor para identificar a máquina da rodada remota.")
    return args


def main() -> None:
    args = parse_args()
    mode = "remoto" if args.remoto else "local"
    profile = "quick" if args.quick else "full"
    workload = dict(PRESETS[profile], payload_size=1024, timeout=5.0, delay_ms=args.delay_ms)
    root = args.resultados.resolve()
    root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
    run = Path(tempfile.mkdtemp(prefix=f"{stamp}-{mode}-", dir=root))
    print(f"Pasta da rodada: {run}", flush=True)
    raw = run / "raw_results.csv"
    metadata = {
        "versao": 1, "modo": mode, "perfil": profile, "host": args.host, "porta": args.port,
        "inicio_utc": now(), "estado": "iniciada", "carga": workload,
        "cliente": {"sistema": platform.platform(), "python": platform.python_version(),
                    "arquitetura": platform.machine()},
        "servidor": args.servidor or "mesma máquina do cliente",
        "conexao": args.conexao or ("loopback" if not args.remoto else "não informada"),
    }

    def save_metadata(state: str) -> None:
        metadata["estado"] = state
        (run / "rodada.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    save_metadata("iniciada")
    process = None
    try:
        if not args.remoto:
            process = subprocess.Popen(
                [sys.executable, str(PROJECT_DIR / "server.py"), "--host", args.host,
                 "--port", str(args.port), "--delay-ms", str(args.delay_ms)],
                cwd=PROJECT_DIR,
            )
            wait_for_server(args.host, args.port, process)
        subprocess.run(
            [sys.executable, str(PROJECT_DIR / "benchmark.py"), "--host", args.host,
             "--port", str(args.port), "--clients", ",".join(map(str, workload["clients"])),
             "--requests", str(workload["requests"]), "--warmup", str(workload["warmup"]),
             "--repeats", str(workload["repeats"]), "--cooldown", str(workload["cooldown"]),
             "--payload-size", str(workload["payload_size"]), "--timeout", str(workload["timeout"]),
             "--output", str(raw)], cwd=PROJECT_DIR, check=True,
        )
        subprocess.run(
            [sys.executable, str(PROJECT_DIR / "plot_results.py"), "--input", str(raw),
             "--summary", str(run / "summary.csv"), "--output", str(run / "benchmark.png")],
            cwd=PROJECT_DIR, check=True,
        )
    except (OSError, RuntimeError, subprocess.CalledProcessError, KeyboardInterrupt) as exc:
        metadata.update(fim_utc=now(), erro=type(exc).__name__)
        save_metadata("falhou")
        raise SystemExit(f"Rodada não concluída: {exc}") from None
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    metadata["fim_utc"] = now()
    save_metadata("concluida")
    print(f"Rodada concluída: {run}", flush=True)


if __name__ == "__main__":
    main()
