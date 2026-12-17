"""Compara p95 e vazão de duas rodadas equivalentes, sem misturar cargas."""

from __future__ import annotations

import argparse
import csv
import ipaddress
import json
import math
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_run(path: Path, mode: str) -> tuple[dict, dict[int, tuple[float, float]]]:
    meta = json.loads((path / "rodada.json").read_text(encoding="utf-8"))
    if meta.get("versao") != 1 or meta.get("estado") != "concluida" or meta.get("modo") != mode:
        raise ValueError(f"{path}: esperava uma rodada {mode} concluída.")
    workload = meta["carga"]
    scenarios = {}
    with (path / "summary.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            clients = int(row["clients"])
            expected = clients * workload["requests"] * workload["repeats"]
            if clients in scenarios:
                raise ValueError(f"{path}: cenário duplicado para {clients} clientes.")
            if int(row["errors"]) or int(row["successful_requests"]) != expected:
                raise ValueError(f"{path}: cenário incompleto ou com erros ({clients} clientes).")
            metrics = float(row["p95_latency_ms"]), float(row["mean_throughput_req_s"])
            if not all(math.isfinite(value) and value >= 0 for value in metrics) or metrics[1] == 0:
                raise ValueError(f"{path}: medidas inválidas para {clients} clientes.")
            scenarios[clients] = metrics
    if set(scenarios) != set(workload["clients"]) or not scenarios:
        raise ValueError(f"{path}: cenários não correspondem ao registro da rodada.")
    return meta, scenarios


def compare(local: Path, remote: Path, output: Path) -> Path:
    local_meta, local_values = read_run(local, "local")
    remote_meta, remote_values = read_run(remote, "remoto")
    if local_meta["carga"] != remote_meta["carga"]:
        raise ValueError("Cargas diferentes. Use o mesmo perfil e atraso nas duas rodadas.")
    loopback = ipaddress.ip_address(remote_meta["host"]).is_loopback
    if loopback:
        print("Atenção: a rodada remota usou localhost. Isto só valida o fluxo, não mede a LAN.")
    remote_label = "Remoto (também loopback)" if loopback else "Remoto (IPv4 privado)"
    output.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="comparacao-", dir=output))
    counts = sorted(local_values)
    with (folder / "comparacao.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("clientes", "p95_local_ms", "p95_remoto_ms", "diferenca_p95_ms",
                         "vazao_local_req_s", "vazao_remota_req_s", "diferenca_vazao_req_s"))
        for n in counts:
            local_p95, local_rate = local_values[n]
            remote_p95, remote_rate = remote_values[n]
            writer.writerow((n, *(f"{v:.6f}" for v in (
                local_p95, remote_p95, remote_p95 - local_p95,
                local_rate, remote_rate, remote_rate - local_rate))))
    (folder / "comparacao.json").write_text(
        json.dumps({
            "versao": 1, "local": local.name, "remoto": remote.name,
            "host_remoto_loopback": loopback, "carga": local_meta["carga"],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.1), layout="constrained")
    positions = range(len(counts))
    for metric, (axis, title, unit) in enumerate(zip(
        axes, ("Tempo de resposta: p95", "Vazão média"),
        ("Milissegundos", "Requisições por segundo"),
    )):
        axis.plot(positions, [local_values[n][metric] for n in counts],
                  color="#1763A6", marker="o", label="Mesmo computador")
        axis.plot(positions, [remote_values[n][metric] for n in counts],
                  color="#B74825", marker="s", linestyle="--", label=remote_label)
        axis.set(title=title, xlabel="Clientes simultâneos", ylabel=unit, ylim=(0, None))
        axis.set_xticks(positions, counts)
        axis.grid(axis="y", alpha=0.25)
        axis.legend(frameon=False)
    figure.suptitle("TCP em Python • validação local" if loopback else "TCP em Python • localhost × rede local")
    try:
        figure.savefig(folder / "comparacao.png", dpi=170)
    finally:
        plt.close(figure)
    return folder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local", type=Path, help="Pasta da rodada criada sem --remoto.")
    parser.add_argument("remoto", type=Path, help="Pasta da rodada criada com --remoto.")
    parser.add_argument("--resultados", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    try:
        folder = compare(args.local, args.remoto, args.resultados)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Não foi possível comparar: {exc}\n")
    print(f"Comparação salva em: {folder.resolve()}")


if __name__ == "__main__":
    main()
