"""In-memory transport for testing MCP servers without network overhead."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import anyio
from anyio.streams.memory import MemoryObjectReceiveStream, MemoryObjectSendStream

from mcp.server import Server
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_client_server_memory_streams
from mcp.shared.message import SessionMessage


@asynccontextmanager
async def create_in_memory_transport(
    server: Server[Any] | FastMCP,
    *,
    raise_exceptions: bool = False,
) -> AsyncGenerator[
    tuple[
        MemoryObjectReceiveStream[SessionMessage | Exception],
        MemoryObjectSendStream[SessionMessage],
    ],
    None,
]:
    """
    Create an in-memory transport connected to a server.

    This starts the server in a background task and returns streams
    for client-side communication. The server is automatically stopped
    when the context manager exits.

    Args:
        server: The MCP server to connect to (Server or FastMCP instance)
        raise_exceptions: Whether to raise exceptions from the server

    Yields:
        A tuple of (read_stream, write_stream) for communicating with the server

    Example:
        server = FastMCP("test")

        async with create_in_memory_transport(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                # Use the session...
    """
    # Unwrap FastMCP to get underlying Server
    actual_server: Server[Any]
    if isinstance(server, FastMCP):
        actual_server = server._mcp_server  # type: ignore[reportPrivateUsage]
    else:
        actual_server = server

    async with create_client_server_memory_streams() as (client_streams, server_streams):
        client_read, client_write = client_streams
        server_read, server_write = server_streams

        async with anyio.create_task_group() as tg:
            # Start server in background
            tg.start_soon(
                lambda: actual_server.run(
                    server_read,
                    server_write,
                    actual_server.create_initialization_options(),
                    raise_exceptions=raise_exceptions,
                )
            )

            try:
                yield client_read, client_write
            finally:
                tg.cancel_scope.cancel()
