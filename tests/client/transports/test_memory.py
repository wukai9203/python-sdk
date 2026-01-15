"""Tests for InMemoryTransport."""

import pytest
from pydantic import AnyUrl

from mcp.client.transports.memory import InMemoryTransport, create_in_memory_transport
from mcp.server import Server
from mcp.server.fastmcp import FastMCP
from mcp.types import Resource


@pytest.fixture
def simple_server() -> Server:
    """Create a simple MCP server for testing."""
    server = Server(name="test_server")

    @server.list_resources()
    async def handle_list_resources():
        return [
            Resource(
                uri=AnyUrl("memory://test"),
                name="Test Resource",
                description="A test resource",
            )
        ]

    return server


@pytest.fixture
def fastmcp_server() -> FastMCP:
    """Create a FastMCP server for testing."""
    server = FastMCP("test")

    @server.tool()
    def greet(name: str) -> str:
        """Greet someone by name."""
        return f"Hello, {name}!"

    @server.resource("test://resource")
    def test_resource() -> str:
        """A test resource."""
        return "Test content"

    return server


class TestInMemoryTransport:
    """Tests for the InMemoryTransport class."""

    def test_create_linked_pair(self):
        """Test that create_linked_pair creates two linked transports."""
        client_transport, server_transport = InMemoryTransport.create_linked_pair()

        assert client_transport is not None
        assert server_transport is not None
        assert client_transport is not server_transport

    @pytest.mark.anyio
    async def test_connect_returns_streams(self):
        """Test that connect returns read and write streams."""
        client_transport, _ = InMemoryTransport.create_linked_pair()

        async with client_transport.connect() as (read_stream, write_stream):
            assert read_stream is not None
            assert write_stream is not None

    @pytest.mark.anyio
    async def test_bidirectional_communication(self):
        """Test that messages can be sent between linked transports."""
        from mcp.shared.message import SessionMessage
        from mcp.types import JSONRPCMessage, JSONRPCRequest

        client_transport, server_transport = InMemoryTransport.create_linked_pair()

        async with client_transport.connect() as (client_read, client_write):
            async with server_transport.connect() as (server_read, server_write):
                # Send message from client to server
                message = JSONRPCMessage(
                    root=JSONRPCRequest(jsonrpc="2.0", id=1, method="test")
                )
                session_message = SessionMessage(message)
                await client_write.send(session_message)

                # Receive on server side
                received = await server_read.receive()
                assert received.message.root.method == "test"

    @pytest.mark.anyio
    async def test_close_transport(self):
        """Test that closing the transport cleans up resources."""
        client_transport, server_transport = InMemoryTransport.create_linked_pair()

        await client_transport.close()
        # Server transport should also be closed when client closes
        # or at least should handle being disconnected gracefully

    @pytest.mark.anyio
    async def test_multiple_messages(self):
        """Test sending multiple messages through the transport."""
        from mcp.shared.message import SessionMessage
        from mcp.types import JSONRPCMessage, JSONRPCRequest

        client_transport, server_transport = InMemoryTransport.create_linked_pair()

        async with client_transport.connect() as (client_read, client_write):
            async with server_transport.connect() as (server_read, server_write):
                # Send multiple messages
                for i in range(3):
                    message = JSONRPCMessage(
                        root=JSONRPCRequest(jsonrpc="2.0", id=i, method=f"test_{i}")
                    )
                    await client_write.send(SessionMessage(message))

                # Receive all messages
                for i in range(3):
                    received = await server_read.receive()
                    assert received.message.root.method == f"test_{i}"


class TestCreateInMemoryTransport:
    """Tests for the create_in_memory_transport function."""

    @pytest.mark.anyio
    async def test_with_server(self, simple_server: Server):
        """Test creating transport with a Server instance."""
        async with create_in_memory_transport(simple_server) as (read_stream, write_stream):
            assert read_stream is not None
            assert write_stream is not None

    @pytest.mark.anyio
    async def test_with_fastmcp(self, fastmcp_server: FastMCP):
        """Test creating transport with a FastMCP instance."""
        async with create_in_memory_transport(fastmcp_server) as (read_stream, write_stream):
            assert read_stream is not None
            assert write_stream is not None

    @pytest.mark.anyio
    async def test_server_is_running(self, fastmcp_server: FastMCP):
        """Test that the server is running and responding to requests."""
        from mcp.client.session import ClientSession

        async with create_in_memory_transport(fastmcp_server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                result = await session.initialize()
                assert result is not None
                assert result.serverInfo.name == "test"

    @pytest.mark.anyio
    async def test_list_tools(self, fastmcp_server: FastMCP):
        """Test listing tools through the transport."""
        from mcp.client.session import ClientSession

        async with create_in_memory_transport(fastmcp_server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                assert len(tools_result.tools) > 0
                tool_names = [t.name for t in tools_result.tools]
                assert "greet" in tool_names

    @pytest.mark.anyio
    async def test_call_tool(self, fastmcp_server: FastMCP):
        """Test calling a tool through the transport."""
        from mcp.client.session import ClientSession

        async with create_in_memory_transport(fastmcp_server) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool("greet", {"name": "World"})
                assert result is not None
                assert len(result.content) > 0
                assert "Hello, World!" in str(result.content[0])
