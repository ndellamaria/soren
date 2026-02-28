from typing import Any, List, Optional, Tuple

from agents import Agent, function_tool
from pydantic import BaseModel, Field

from .world import World


class CreateAgentInput(BaseModel):
    name: str = Field(description="The name of the agent to create")
    system_prompt: str = Field(
        description="The system prompt that defines the agent's behavior and knowledge"
    )
    tools: Optional[List[str]] = Field(
        default=None,
        description="Optional list of tool names to associate with the agent",
    )


def create_tools(world: World) -> Tuple[Any, Any]:
    """Return tool callables for creating and listing agents in the world."""

    @function_tool
    async def create_agent(input: CreateAgentInput) -> str:
        agent = Agent(
            name=input.name,
            model="gpt-4",
            instructions=input.system_prompt,
        )
        await world.add_agent(
            name=input.name,
            system_prompt=input.system_prompt,
            agent=agent,
            tools=input.tools,
        )
        return f"Created agent '{input.name}'."

    @function_tool
    async def list_agents() -> List[str]:
        return await world.list_agents()

    return create_agent, list_agents
