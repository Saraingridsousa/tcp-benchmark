"""Funcoes compartilhadas pelo cliente e pelo servidor TCP."""

from __future__ import annotations

import socket
import struct


HEADER = struct.Struct("!I")
DEFAULT_MAX_MESSAGE_SIZE = 1024 * 1024


class ProtocolError(Exception):
    """Indica uma mensagem invalida no protocolo do experimento."""


def receive_exactly(sock: socket.socket, size: int) -> bytes:
    """Recebe exatamente size bytes ou informa que a conexao terminou."""
    chunks: list[bytes] = []
    remaining = size

    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise ConnectionError("A conexao foi encerrada antes do fim da mensagem.")
        chunks.append(chunk)
        remaining -= len(chunk)

    return b"".join(chunks)


def build_frame(payload: bytes) -> bytes:
    """Adiciona um cabecalho de 4 bytes com o tamanho da mensagem."""
    return HEADER.pack(len(payload)) + payload


def receive_message(
    sock: socket.socket,
    max_message_size: int = DEFAULT_MAX_MESSAGE_SIZE,
) -> bytes:
    """Recebe uma mensagem completa, mesmo que o TCP a divida em pacotes."""
    header = receive_exactly(sock, HEADER.size)
    (message_size,) = HEADER.unpack(header)

    if message_size > max_message_size:
        raise ProtocolError(
            f"Mensagem de {message_size} bytes excede o limite de "
            f"{max_message_size} bytes."
        )

    return receive_exactly(sock, message_size)
