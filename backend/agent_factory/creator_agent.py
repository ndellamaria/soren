import os
from typing import Dict, List

from agents import Agent, Runner


class CreatorAgent:
    """Orchestrates a two-agent conversation between Sophie and Alberto."""

    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4")
        self.spawned_agents: Dict[str, Agent] = {}
        self.dialogue_history: List[Dict[str, str]] = []
        self.scene: str = ""

        self.creator = Agent(
            name="Creator",
            model=self.model,
            instructions=(
                "Write only an opening scene for Sophie and Alberto. "
                "Keep it 2-4 sentences, vivid but concise, accessible to a 14-year-old. "
                "Do not include dialogue."
            ),
        )

    @staticmethod
    def _extract_output(response: object) -> str:
        if hasattr(response, "final_output"):
            return str(response.final_output)
        if hasattr(response, "output_text"):
            return str(response.output_text)
        return str(response)

    def _register_agents(self) -> None:
        self.spawned_agents["Sophie"] = Agent(
            name="Sophie",
            model=self.model,
            instructions=(
                "You are Sophie, a bright and curious 14-year-old asking honest "
                "philosophical questions. Speak naturally, 1-3 sentences."
            ),
        )
        self.spawned_agents["Alberto"] = Agent(
            name="Alberto",
            model=self.model,
            instructions=(
                "You are Alberto, a calm philosophy mentor. Respond clearly to Sophie, "
                "use simple language, and guide with Socratic questions. Speak in 1-3 sentences."
            ),
        )

    def _history_as_text(self) -> str:
        if not self.dialogue_history:
            return "(none yet)"
        return "\n".join(
            f"{turn['speaker']}: {turn['message']}" for turn in self.dialogue_history
        )

    async def _generate_scene(self) -> str:
        response = await Runner.run(
            self.creator,
            input=[{"role": "user", "content": "Set the opening scene."}],
        )
        self.scene = self._extract_output(response).strip()
        return self.scene

    async def run_scene_dialogue(self, turns: int = 10) -> str:
        """Generate a scene, then run an autonomous alternating dialogue."""
        if not self.api_key:
            raise RuntimeError("Missing OPENAI_API_KEY")

        self.dialogue_history = []
        self._register_agents()
        await self._generate_scene()

        for turn_index in range(turns):
            speaker_name = "Sophie" if turn_index % 2 == 0 else "Alberto"
            listener_name = "Alberto" if speaker_name == "Sophie" else "Sophie"
            speaker_agent = self.spawned_agents[speaker_name]

            if turn_index == 0:
                task = (
                    "Start the conversation with one thoughtful question about existence "
                    "or consciousness."
                )
            else:
                task = f"Respond directly to {listener_name}'s last point and move the discussion forward."

            prompt = (
                f"Scene:\n{self.scene}\n\n"
                f"Conversation so far:\n{self._history_as_text()}\n\n"
                f"Task: {task}\n"
                f"Output only what {speaker_name} says, with no name prefix."
            )

            response = await Runner.run(
                speaker_agent, input=[{"role": "user", "content": prompt}]
            )
            message = self._extract_output(response).strip()
            self.dialogue_history.append({"speaker": speaker_name, "message": message})

        dialogue_lines = [
            f"{turn['speaker']}: {turn['message']}" for turn in self.dialogue_history
        ]
        return f"Scene:\n{self.scene}\n\nDialogue:\n" + "\n".join(dialogue_lines)

    def list_agents(self) -> List[str]:
        return sorted(self.spawned_agents.keys())

    def get_dialogue_history(self) -> List[Dict[str, str]]:
        return self.dialogue_history.copy()
