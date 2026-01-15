"""Tests for in-memory transport."""

import pytest
from pydantic import AnyUrl

from mcp.client.transports.memory import create_in_memory_transport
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
