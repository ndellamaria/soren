import asyncio
import uuid
from typing import Optional, Any, Dict, List
from dataclasses import dataclass, field
from datetime import datetime
from agents import Agent



@dataclass
class Message:
    """A message in a conversation.

    Dataclasses auto-generate __init__, __repr__, and __eq__ methods,
    making it cleaner than writing a class with manual __init__."""
    timestamp: datetime
    from_agent: str
    to_agent: Optional[str]  # None for broadcasts
    content: str
    conversation_id: str

@dataclass
class AgentWrapper:
    """Wrapper around an Agent instance with metadata.

    Stores the agent along with its configuration and creation time."""
    name: str
    system_prompt: str
    agent: Agent
    tools: Optional[List[Any]] = None
    created_at: datetime = field(default_factory=datetime.now)  # Auto-generates timestamp


class World:
    """World state containing agents and dialogues. Thread safe for concurrent agent actions.

    This is essentially an in-memory database that stores:
    - All agents in the world
    - All messages ever sent
    - Conversations (grouped messages)
    """

    def __init__(self):
        # These are instances, not type annotations
        self.agents: Dict[str, AgentWrapper] = {}
        self.messages: List[Message] = []
        self.conversations: Dict[str, List[Message]] = {}
        # AsyncIO lock ensures only one agent modifies state at a time
        self._lock = asyncio.Lock()


    async def add_agent(
        self,
        name: str,
        system_prompt: str,
        agent: Agent,
        tools: Optional[List[Any]] = None
    ) -> AgentWrapper:
        """Add a new agent to the world"""
        async with self._lock:
            if name in self.agents:
                raise ValueError(f"Agent {name} already exists")

            wrapper = AgentWrapper(
                name=name,
                system_prompt=system_prompt,
                tools=tools,
                agent=agent,
                created_at=datetime.now()
            )
            self.agents[name] = wrapper
            print(f"[World] Added agent: {name}")
            return wrapper
        
    async def get_agent(self, name: str) -> Optional[AgentWrapper]:
        """Get an agent by name, returns None if not found"""
        async with self._lock:
            return self.agents.get(name)

    async def list_agents(self) -> List[str]:
        """List all agent names"""
        async with self._lock:
            return list(self.agents.keys())

    async def remove_agent(self, name: str) -> bool:
        """Remove an agent from the world"""
        async with self._lock:
            if name not in self.agents:
                return False
            del self.agents[name]
            print(f"[World] Removed agent: {name}")
            return True

    async def add_message(
        self,
        from_agent: str,
        content: str,
        to_agent: Optional[str] = None,
        conversation_id: Optional[str] = None
    ) -> Message:
        """Record a message in the world.

        Strategy: Use sorted agent names for consistent conversation IDs.
        This ensures messages between Sophie and Alberto always use the same ID
        regardless of who initiates the conversation."""
        async with self._lock:
            if not conversation_id:
                if to_agent:
                    # Direct message - use sorted names for consistent ID
                    conversation_id = f"{min(from_agent, to_agent)}-{max(from_agent, to_agent)}"
                else:
                    # Broadcast or creator message
                    conversation_id = f"{from_agent}-broadcast-{datetime.now().timestamp()}"

            message = Message(
                timestamp=datetime.now(),
                from_agent=from_agent,
                to_agent=to_agent,
                content=content,
                conversation_id=conversation_id
            )

            if conversation_id not in self.conversations:
                self.conversations[conversation_id] = []
            self.conversations[conversation_id].append(message)
            self.messages.append(message)

            print(f"[World] Message: {from_agent} -> {to_agent or 'broadcast'}: {content[:50]}...")
            return message

    async def get_conversation(self, conversation_id: str) -> List[Message]:
        """Get all messages in a specific conversation"""
        async with self._lock:
            return self.conversations.get(conversation_id, []).copy()

    async def get_agent_conversations(self, agent_name: str) -> List[str]:
        """Get all conversation IDs involving a specific agent"""
        async with self._lock:
            conversation_ids = set()
            for msg in self.messages:
                if msg.from_agent == agent_name or msg.to_agent == agent_name:
                    conversation_ids.add(msg.conversation_id)
            return list(conversation_ids)

    async def get_recent_messages(self, limit: int = 50) -> List[Message]:
        """Get the most recent messages across all conversations"""
        async with self._lock:
            return self.messages[-limit:].copy()

    async def get_world_state(self) -> Dict[str, Any]:
        """Get the complete state of the world for monitoring"""
        async with self._lock:
            agent_summaries = []
            for name, wrapper in self.agents.items():
                agent_summaries.append({
                    "name": name,
                    "created_at": wrapper.created_at.isoformat(),
                    "system_prompt_preview": wrapper.system_prompt[:100] + "..."
                        if len(wrapper.system_prompt) > 100 else wrapper.system_prompt
                })

            recent_activity = []
            for msg in self.messages[-20:]:
                recent_activity.append({
                    "timestamp": msg.timestamp.isoformat(),
                    "from": msg.from_agent,
                    "to": msg.to_agent or "broadcast",
                    "content_preview": msg.content[:100] + "..."
                        if len(msg.content) > 100 else msg.content
                })

            return {
                "agent_count": len(self.agents),
                "agents": agent_summaries,
                "total_messages": len(self.messages),
                "conversation_count": len(self.conversations),
                "recent_activity": recent_activity,
                "active_conversations": list(self.conversations.keys())
            }  