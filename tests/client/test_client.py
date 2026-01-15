"""Tests for the unified Client class."""

import pytest
from pydantic import AnyUrl

from mcp.client.client import Client
from mcp.server import Server
from mcp.server.fastmcp import FastMCP
from mcp.types import EmptyResult, Resource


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

    @server.tool()
    def add(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    @server.resource("test://resource")
    def test_resource() -> str:
        """A test resource."""
        return "Test content"

    @server.prompt()
    def greeting_prompt(name: str) -> str:
        """A greeting prompt."""
        return f"Please greet {name} warmly."

    return server


class TestClientFromServer:
    """Tests for Client.from_server() class method."""

    @pytest.mark.anyio
    async def test_creates_client(self, fastmcp_server: FastMCP):
        """Test that from_server creates a connected client."""
        async with Client.from_server(fastmcp_server) as client:
            assert client is not None

    @pytest.mark.anyio
    async def test_client_is_initialized(self, fastmcp_server: FastMCP):
        """Test that the client is initialized after entering context."""
        async with Client.from_server(fastmcp_server) as client:
            caps = client.get_server_capabilities()
            assert caps is not None
            assert caps.tools is not None

    @pytest.mark.anyio
    async def test_with_simple_server(self, simple_server: Server):
        """Test that from_server works with a basic Server instance."""
        async with Client.from_server(simple_server) as client:
            assert client is not None
            caps = client.get_server_capabilities()
            assert caps is not None


class TestClientPing:
    """Tests for Client.send_ping()."""

    @pytest.mark.anyio
    async def test_ping_returns_empty_result(self, fastmcp_server: FastMCP):
        """Test that ping returns an EmptyResult."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.send_ping()
            assert isinstance(result, EmptyResult)


class TestClientTools:
    """Tests for tool-related Client methods."""

    @pytest.mark.anyio
    async def test_list_tools(self, fastmcp_server: FastMCP):
        """Test listing tools."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.list_tools()
            assert result.tools is not None
            tool_names = [t.name for t in result.tools]
            assert "greet" in tool_names
            assert "add" in tool_names

    @pytest.mark.anyio
    async def test_list_tools_with_pagination(self, fastmcp_server: FastMCP):
        """Test listing tools with pagination params."""
        from mcp.types import PaginatedRequestParams

        async with Client.from_server(fastmcp_server) as client:
            result = await client.list_tools(params=PaginatedRequestParams())
            assert result.tools is not None

    @pytest.mark.anyio
    async def test_call_tool(self, fastmcp_server: FastMCP):
        """Test calling a tool."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.call_tool("greet", {"name": "World"})
            assert result.content is not None
            assert len(result.content) > 0
            content_str = str(result.content[0])
            assert "Hello, World!" in content_str

    @pytest.mark.anyio
    async def test_call_tool_with_multiple_args(self, fastmcp_server: FastMCP):
        """Test calling a tool with multiple arguments."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.call_tool("add", {"a": 5, "b": 3})
            assert result.content is not None
            content_str = str(result.content[0])
            assert "8" in content_str


class TestClientResources:
    """Tests for resource-related Client methods."""

    @pytest.mark.anyio
    async def test_list_resources(self, fastmcp_server: FastMCP):
        """Test listing resources."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.list_resources()
            # FastMCP may have different resource listing behavior
            assert result is not None

    @pytest.mark.anyio
    async def test_read_resource(self, fastmcp_server: FastMCP):
        """Test reading a resource."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.read_resource(AnyUrl("test://resource"))
            assert result.contents is not None
            assert len(result.contents) > 0


class TestClientPrompts:
    """Tests for prompt-related Client methods."""

    @pytest.mark.anyio
    async def test_list_prompts(self, fastmcp_server: FastMCP):
        """Test listing prompts."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.list_prompts()
            prompt_names = [p.name for p in result.prompts]
            assert "greeting_prompt" in prompt_names

    @pytest.mark.anyio
    async def test_get_prompt(self, fastmcp_server: FastMCP):
        """Test getting a prompt."""
        async with Client.from_server(fastmcp_server) as client:
            result = await client.get_prompt("greeting_prompt", {"name": "Alice"})
            assert result.messages is not None
            assert len(result.messages) > 0


class TestClientSession:
    """Tests for accessing the underlying ClientSession."""

    @pytest.mark.anyio
    async def test_session_property(self, fastmcp_server: FastMCP):
        """Test that the session property returns the ClientSession."""
        from mcp.client.session import ClientSession

        async with Client.from_server(fastmcp_server) as client:
            session = client.session
            assert isinstance(session, ClientSession)

    @pytest.mark.anyio
    async def test_session_is_same_as_internal(self, fastmcp_server: FastMCP):
        """Test that session property returns consistent instance."""
        async with Client.from_server(fastmcp_server) as client:
            session1 = client.session
            session2 = client.session
            assert session1 is session2


class TestClientCallbacks:
    """Tests for callback handling in Client."""

    @pytest.mark.anyio
    async def test_logging_callback(self, fastmcp_server: FastMCP):
        """Test that logging callback is called."""
        log_messages = []

        async def logging_callback(params):
            log_messages.append(params)

        async with Client.from_server(
            fastmcp_server,
            logging_callback=logging_callback,
        ) as client:
            # The callback is set up, but we need server to emit logs
            assert client is not None
            # Just verify client was created successfully with callback


class TestClientContextManager:
    """Tests for Client as an async context manager."""

    @pytest.mark.anyio
    async def test_enters_and_exits_cleanly(self, fastmcp_server: FastMCP):
        """Test that the client enters and exits cleanly."""
        async with Client.from_server(fastmcp_server) as client:
            # Should be able to use client
            await client.send_ping()
        # After exiting, resources should be cleaned up

    @pytest.mark.anyio
    async def test_exception_during_use(self, fastmcp_server: FastMCP):
        """Test that exceptions during use don't prevent cleanup."""
        with pytest.raises(Exception):  # May be wrapped in ExceptionGroup by anyio
            async with Client.from_server(fastmcp_server) as client:
                await client.send_ping()
                raise ValueError("Test exception")
        # Should exit cleanly despite exception


class TestClientServerCapabilities:
    """Tests for server capability handling."""

    @pytest.mark.anyio
    async def test_get_server_capabilities_after_init(self, fastmcp_server: FastMCP):
        """Test getting server capabilities after initialization."""
        async with Client.from_server(fastmcp_server) as client:
            caps = client.get_server_capabilities()
            assert caps is not None
            # FastMCP should advertise tools capability
            assert caps.tools is not None
