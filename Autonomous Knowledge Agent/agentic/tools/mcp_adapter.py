"""MCP Adapter to convert FastMCP servers to LangChain tools."""

from typing import Any, Callable
from langchain.tools import StructuredTool
from pydantic import BaseModel, Field, create_model


def create_tool_from_mcp_function(func: Callable, name: str, description: str) -> StructuredTool:
    """
    Create a LangChain StructuredTool from an MCP function.
    
    Args:
        func: The MCP tool function
        name: Tool name
        description: Tool description
        
    Returns:
        LangChain StructuredTool instance
    """
    # Get function signature
    import inspect
    sig = inspect.signature(func)
    
    # Create dynamic Pydantic model for input schema
    fields = {}
    for param_name, param in sig.parameters.items():
        if param_name == 'self':
            continue
            
        # Determine type annotation
        param_type = param.annotation if param.annotation != inspect.Parameter.empty else str
        
        # Determine default value
        if param.default != inspect.Parameter.empty:
            fields[param_name] = (param_type, param.default)
        else:
            fields[param_name] = (param_type, ...)
    
    # Create Pydantic model dynamically
    InputModel = create_model(f"{name}Input", **fields)
    
    # Create the tool
    tool = StructuredTool(
        name=name,
        description=description,
        func=func,
        args_schema=InputModel
    )
    
    return tool


def get_tools_from_mcp_server(mcp_server) -> list[StructuredTool]:
    """
    Extract all tools from a FastMCP server and convert to LangChain tools.
    
    Args:
        mcp_server: FastMCP server instance
        
    Returns:
        List of LangChain StructuredTool instances
    """
    tools = []
    
    # Get all tool functions from the MCP server
    for tool_name, tool_func in mcp_server._tools.items():
        # Extract description from docstring
        description = tool_func.__doc__ or f"Execute {tool_name}"
        description = description.strip().split('\n')[0]  # First line only
        
        # Create LangChain tool
        lc_tool = create_tool_from_mcp_function(
            func=tool_func,
            name=tool_name,
            description=description
        )
        
        tools.append(lc_tool)
    
    return tools


def initialize_all_tools():
    """
    Initialize all MCP servers and convert to LangChain tools.
    
    Returns:
        Dictionary with categorized tools
    """
    from agentic.tools import cultpass_tools_server
    from agentic.tools import udahub_tools_server
    from agentic.tools import knowledge_tools_server
    
    # Get tools from each server
    cultpass_tools = get_tools_from_mcp_server(cultpass_tools_server.mcp)
    udahub_tools = get_tools_from_mcp_server(udahub_tools_server.mcp)
    knowledge_tools = get_tools_from_mcp_server(knowledge_tools_server.mcp)
    
    return {
        "cultpass_tools": cultpass_tools,
        "udahub_tools": udahub_tools,
        "knowledge_tools": knowledge_tools,
        "all_tools": cultpass_tools + udahub_tools + knowledge_tools
    }


def get_tools_for_agent(agent_type: str) -> list[StructuredTool]:
    """
    Get appropriate tools for a specific agent type.
    
    Args:
        agent_type: Type of agent ("knowledge", "action", "escalation")
        
    Returns:
        List of tools appropriate for the agent
    """
    all_tools = initialize_all_tools()
    
    if agent_type == "knowledge":
        return all_tools["knowledge_tools"]
    elif agent_type == "action":
        return all_tools["cultpass_tools"] + all_tools["udahub_tools"]
    elif agent_type == "escalation":
        return all_tools["udahub_tools"]
    else:
        return []


