"""In-memory transport for creating clients and servers that communicate within the same process."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from anyio.streams.memory import MemoryObjectReceiveStream, MemoryObjectSendStream

from mcp.server import Server
from mcp.server.fastmcp import FastMCP
from mcp.shared.message import SessionMessage


class InMemoryTransport:
    """
    In-memory transport for creating clients and servers that talk to each other
    within the same process.

    This transport creates a pair of linked memory streams that can be used
    for bidirectional communication between a client and server.

    Example:
        client_transport, server_transport = InMemoryTransport.create_linked_pair()
        # Pass client_transport to Client
        # Pass server_transport to Server
    """

    def __init__(self) -> None:
        """Initialize the in-memory transport."""
        self._other_transport: InMemoryTransport | None = None
        self._read_stream: MemoryObjectReceiveStream[SessionMessage | Exception] | None = None
        self._write_stream: MemoryObjectSendStream[SessionMessage] | None = None

    @classmethod
    def create_linked_pair(cls) -> tuple[InMemoryTransport, InMemoryTransport]:
        """
        Creates a pair of linked in-memory transports that can communicate with each other.

        One should be passed to a Client and one to a Server.

        Returns:
            A tuple of (client_transport, server_transport)
        """
        raise NotImplementedError("InMemoryTransport.create_linked_pair is not yet implemented")

    @asynccontextmanager
    async def connect(
        self,
    ) -> AsyncGenerator[
        tuple[
            MemoryObjectReceiveStream[SessionMessage | Exception],
            MemoryObjectSendStream[SessionMessage],
        ],
        None,
    ]:
        """
        Connect to the transport and return streams for communication.

        Yields:
            A tuple of (read_stream, write_stream) for bidirectional communication
        """
        # Stub: yield fake values, actual implementation will provide real streams
        yield (None, None)  # type: ignore[misc]
        raise NotImplementedError("InMemoryTransport.connect is not yet implemented")

    async def close(self) -> None:
        """Close the transport and clean up resources."""
        raise NotImplementedError("InMemoryTransport.close is not yet implemented")


@asynccontextmanager
async def create_in_memory_transport(
    server: Server[Any] | FastMCP,
) -> AsyncGenerator[
    tuple[
        MemoryObjectReceiveStream[SessionMessage | Exception],
        MemoryObjectSendStream[SessionMessage],
    ],
    None,
]:
    """
    Create an in-memory transport connected to a server.

    This is a convenience function that creates a pair of linked transports,
    starts the server, and returns the client-side streams.

    Args:
        server: The MCP server to connect to (Server or FastMCP instance)

    Yields:
        A tuple of (read_stream, write_stream) for communicating with the server

    Example:
        server = FastMCP("test")

        async with create_in_memory_transport(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                # Use the session...
    """
    raise NotImplementedError("create_in_memory_transport is not yet implemented")
    # This yield is unreachable but needed for the type signature
    yield (None, None)  # type: ignore[misc]
