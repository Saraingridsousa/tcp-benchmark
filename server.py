"""Servidor TCP concorrente usado no experimento de tempo de resposta."""

from __future__ import annotations

import argparse
import socket
import socketserver
import time

from protocol import DEFAULT_MAX_MESSAGE_SIZE, ProtocolError, build_frame, receive_message


class EchoRequestHandler(socketserver.BaseRequestHandler):
    """Atende uma conexao e devolve cada mensagem recebida."""

    def setup(self) -> None:
        self.request.settimeout(self.server.connection_timeout)
        self.request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def handle(self) -> None:
        server = self.server
        while True:
            try:
                payload = receive_message(self.request, server.max_message_size)
            except (ConnectionError, ConnectionResetError, socket.timeout):
                return
            except ProtocolError as exc:
                if server.verbose:
                    print(f"Mensagem recusada de {self.client_address}: {exc}")
                return

            if server.delay_seconds:
                time.sleep(server.delay_seconds)

            try:
                self.request.sendall(build_frame(payload))
            except (BrokenPipeError, ConnectionResetError, socket.timeout):
                return


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Servidor com uma thread por conexao de cliente."""

    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def __init__(
        self,
        server_address: tuple[str, int],
        *,
        delay_ms: float = 0.0,
        max_message_size: int = DEFAULT_MAX_MESSAGE_SIZE,
        connection_timeout: float = 30.0,
        verbose: bool = False,
    ) -> None:
        self.delay_seconds = delay_ms / 1000.0
        self.max_message_size = max_message_size
        self.connection_timeout = connection_timeout
        self.verbose = verbose
        super().__init__(server_address, EchoRequestHandler)


def make_server(
    host: str,
    port: int,
    *,
    delay_ms: float = 0.0,
    max_message_size: int = DEFAULT_MAX_MESSAGE_SIZE,
    connection_timeout: float = 30.0,
    verbose: bool = False,
) -> ThreadedTCPServer:
    return ThreadedTCPServer(
        (host, port),
        delay_ms=delay_ms,
        max_message_size=max_message_size,
        connection_timeout=connection_timeout,
        verbose=verbose,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Servidor TCP concorrente para o experimento de latencia."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument(
        "--delay-ms",
        type=float,
        default=0.0,
        help="Atraso artificial por resposta, em milissegundos (padrao: 0).",
    )
    parser.add_argument(
        "--max-message-size", type=int, default=DEFAULT_MAX_MESSAGE_SIZE
    )
    parser.add_argument("--connection-timeout", type=float, default=30.0)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    if not 0 <= args.port <= 65535:
        parser.error("--port deve estar entre 0 e 65535.")
    if args.delay_ms < 0:
        parser.error("--delay-ms nao pode ser negativo.")
    if args.max_message_size <= 0:
        parser.error("--max-message-size deve ser positivo.")
    return args


def main() -> None:
    args = parse_args()
    server = make_server(
        args.host,
        args.port,
        delay_ms=args.delay_ms,
        max_message_size=args.max_message_size,
        connection_timeout=args.connection_timeout,
        verbose=args.verbose,
    )
    address = server.server_address
    print(
        f"Servidor TCP ouvindo em {address[0]}:{address[1]} "
        f"(delay={args.delay_ms:g} ms). Pressione Ctrl+C para encerrar.",
        flush=True,
    )

    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        print("\nEncerrando o servidor...", flush=True)
    finally:
        server.server_close()
        print("Servidor encerrado.", flush=True)


if __name__ == "__main__":
    main()
