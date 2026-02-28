from __future__ import annotations

import os
import random
import uuid
from dataclasses import dataclass, field
from html import escape
from typing import Dict, List, Optional
from urllib.parse import quote as urlquote

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agents import Agent, Runner


load_dotenv()

app = FastAPI(title="Soren Story API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartStoryRequest(BaseModel):
    theme: str = Field(default="How people first began to ask philosophical questions")
    era: str = Field(default="Ancient Greece")
    learner_age: int = Field(default=14, ge=10, le=18)


class StepStoryRequest(BaseModel):
    session_id: str
    choice: Optional[str] = None
    user_input: Optional[str] = None


class Turn(BaseModel):
    speaker: str
    message: str
    kind: str = "dialogue"


class QuoteEntry(BaseModel):
    philosopher: str
    quote: str


class StoryStateResponse(BaseModel):
    session_id: str
    title: str
    scene: str
    scene_image_url: Optional[str] = None
    agents: List[str]
    transcript: List[Turn]
    choices: List[str]
    turn_index: int
    done: bool
    mode: str
    guest_philosopher: Optional[str] = None
    quote_entry: Optional[QuoteEntry] = None
    error: Optional[str] = None


@dataclass
class StorySession:
    session_id: str
    title: str
    scene: str
    era: str
    theme: str
    learner_age: int
    agents: Dict[str, Agent] = field(default_factory=dict)
    transcript: List[Dict[str, str]] = field(default_factory=list)
    choices: List[str] = field(default_factory=list)
    turn_index: int = 0
    done: bool = False
    mode: str = "ai"
    guest_philosopher: Optional[str] = None
    quote_entry: Optional[Dict[str, str]] = None
    scene_image_url: Optional[str] = None


class StoryEngine:
    QUOTE_BOOK: Dict[str, List[str]] = {
        "Socrates": [
            "The unexamined life is not worth living.",
            "Wonder is the beginning of wisdom.",
        ],
        "Plato": [
            "The beginning is the most important part of the work.",
            "Knowledge becomes evil if the aim is not virtuous.",
        ],
        "Aristotle": [
            "Knowing yourself is the beginning of all wisdom.",
            "Educating the mind without educating the heart is no education at all.",
        ],
        "Hypatia": [
            "Reserve your right to think, for even to think wrongly is better than not to think at all.",
        ],
        "Confucius": [
            "The man who moves a mountain begins by carrying away small stones.",
            "When we see men of a contrary character, we should turn inward and examine ourselves.",
        ],
        "Ibn Sina": [
            "The world is divided into men who have wit and no religion and men who have religion and no wit.",
        ],
        "Simone de Beauvoir": [
            "Change your life today. Don't gamble on the future, act now, without delay.",
        ],
        "Nietzsche": [
            "He who has a why to live can bear almost any how.",
        ],
    }

    PHILOSOPHER_PROFILES: Dict[str, str] = {
        "Socrates": "Probe assumptions through short, direct questions.",
        "Plato": "Connect everyday examples to deeper abstract forms and ideals.",
        "Aristotle": "Emphasize practical reason, categories, and habits.",
        "Hypatia": "Defend rigorous inquiry and intellectual courage.",
        "Confucius": "Focus on ethics, relationships, and self-cultivation.",
        "Ibn Sina": "Bridge logic, metaphysics, and careful reasoning.",
        "Simone de Beauvoir": "Discuss freedom, responsibility, and social context.",
        "Nietzsche": "Challenge assumptions and provoke value-centered reflection.",
    }

    def __init__(self) -> None:
        self.model = os.getenv("OPENAI_MODEL", "gpt-4")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.image_model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")

        self.image_client = None
        if self.api_key:
            try:
                from openai import OpenAI

                self.image_client = OpenAI(api_key=self.api_key)
            except Exception:
                self.image_client = None

    @staticmethod
    def _extract_output(response: object) -> str:
        if hasattr(response, "final_output"):
            return str(response.final_output).strip()
        if hasattr(response, "output_text"):
            return str(response.output_text).strip()
        return str(response).strip()

    @staticmethod
    def _history_text(session: StorySession) -> str:
        if not session.transcript:
            return "(none yet)"
        return "\n".join(
            f"{turn['speaker']}: {turn['message']}" for turn in session.transcript
        )

    @staticmethod
    def _wrap_text(text: str, width: int = 42) -> List[str]:
        words = text.split()
        lines: List[str] = []
        current: List[str] = []
        current_len = 0
        for word in words:
            if current_len + len(word) + (1 if current else 0) > width:
                lines.append(" ".join(current))
                current = [word]
                current_len = len(word)
            else:
                current.append(word)
                current_len += len(word) + (1 if len(current) > 1 else 0)
        if current:
            lines.append(" ".join(current))
        return lines[:7]

    def _svg_scene_image(self, scene: str, title: str) -> str:
        scene_lines = self._wrap_text(scene)
        title_lines = self._wrap_text(title, width=34)

        y = 170
        text_nodes: List[str] = []
        for line in title_lines:
            text_nodes.append(
                f'<text x="56" y="{y}" font-size="26" fill="#f7fbff" font-family="Georgia, serif">{escape(line)}</text>'
            )
            y += 34

        y = 420
        for line in scene_lines:
            text_nodes.append(
                f'<text x="56" y="{y}" font-size="20" fill="#d7e7fb" font-family="Verdana, sans-serif">{escape(line)}</text>'
            )
            y += 30

        svg = f"""
<svg xmlns='http://www.w3.org/2000/svg' width='1024' height='1024' viewBox='0 0 1024 1024'>
  <defs>
    <linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>
      <stop offset='0%' stop-color='#0d2237'/>
      <stop offset='100%' stop-color='#244f77'/>
    </linearGradient>
  </defs>
  <rect width='1024' height='1024' fill='url(#bg)'/>
  <circle cx='770' cy='205' r='140' fill='#f4d28a' opacity='0.28'/>
  <rect x='40' y='120' width='944' height='760' rx='24' fill='#112f4a' opacity='0.50'/>
  {''.join(text_nodes)}
</svg>
""".strip()
        return f"data:image/svg+xml;utf8,{urlquote(svg)}"

    def _generate_scene_image(self, scene: str, title: str, era: str) -> str:
        if self.image_client is not None:
            try:
                result = self.image_client.images.generate(
                    model=self.image_model,
                    prompt=(
                        f"Illustrate a cinematic scene for a philosophy learning story set in {era}. "
                        f"Scene details: {scene}. Painterly style, warm light, no text in the image."
                    ),
                    size="1024x1024",
                )
                data0 = result.data[0]
                b64 = getattr(data0, "b64_json", None)
                if b64:
                    return f"data:image/png;base64,{b64}"
                url = getattr(data0, "url", None)
                if url:
                    return url
            except Exception as exc:
                print(f"Image generation failed, using SVG fallback: {exc}")

        return self._svg_scene_image(scene=scene, title=title)

    async def _run_agent(self, agent: Agent, prompt: str) -> str:
        response = await Runner.run(agent, input=[{"role": "user", "content": prompt}])
        return self._extract_output(response)

    def _init_agents(self, session: StorySession) -> None:
        session.agents = {
            "Narrator": Agent(
                name="Narrator",
                model=self.model,
                instructions=(
                    "Narrate a vivid but concise educational story about the history of philosophy. "
                    "Keep language accessible to a teenager."
                ),
            ),
            "Sophie": Agent(
                name="Sophie",
                model=self.model,
                instructions=(
                    "You are Sophie, a curious teenager. Ask direct natural questions that push the dialogue forward. "
                    "Speak in 1-2 sentences."
                ),
            ),
            "Alberto": Agent(
                name="Alberto",
                model=self.model,
                instructions=(
                    "You are Alberto, a thoughtful philosophy mentor. "
                    "Answer clearly with examples and one follow-up question. Speak in 2-3 sentences."
                ),
            ),
        }

    def _fallback_line(self, speaker: str, steer: str) -> str:
        seeds = {
            "Sophie": [
                "If people can doubt everything, how did they decide what counts as truth?",
                "Was philosophy born because myths stopped being enough?",
                "Did Socrates teach answers, or mostly better questions?",
            ],
            "Alberto": [
                "Early philosophers shifted from myth to reason, asking what nature is made of.",
                "Socrates treated dialogue as a method: test beliefs until clearer ideas survive.",
                "The key change was method: arguments became tools for shared inquiry.",
            ],
            "Narrator": [
                "A cool wind moved through the olive trees while the lesson deepened.",
                "The courtyard fell quiet as each idea opened another door.",
                "Their discussion widened from one question into a map of traditions.",
            ],
        }
        line = random.choice(seeds[speaker])
        return f"{line} ({steer})" if steer else line

    def _choose_guest(self, steer: str) -> str:
        steer_l = steer.lower()
        if "forms" in steer_l or "ideal" in steer_l:
            return "Plato"
        if "virtue" in steer_l or "habit" in steer_l:
            return "Aristotle"
        if "ethic" in steer_l or "relationship" in steer_l:
            return "Confucius"
        if "freedom" in steer_l or "gender" in steer_l:
            return "Simone de Beauvoir"
        if "metaphysics" in steer_l or "logic" in steer_l:
            return "Ibn Sina"
        pool = list(self.PHILOSOPHER_PROFILES.keys())
        return random.choice(pool)

    def _ensure_guest_agent(self, session: StorySession, philosopher: str) -> None:
        if philosopher in session.agents:
            return
        profile = self.PHILOSOPHER_PROFILES.get(philosopher, "Offer a concise philosophical perspective.")
        session.agents[philosopher] = Agent(
            name=philosopher,
            model=self.model,
            instructions=(
                f"You are {philosopher}. {profile} "
                "Interject in 1-2 sentences with a clear point connected to the current discussion."
            ),
        )

    def _pick_quote(self, philosopher: str) -> Dict[str, str]:
        quotes = self.QUOTE_BOOK.get(philosopher)
        if not quotes:
            philosopher = "Socrates"
            quotes = self.QUOTE_BOOK[philosopher]
        return {"philosopher": philosopher, "quote": random.choice(quotes)}

    async def _generate_choices(self, session: StorySession) -> List[str]:
        if session.mode != "ai":
            return [
                "Ask about Socrates and his method",
                "Shift to Plato and the theory of forms",
                "Challenge Alberto: how is this useful today?",
            ]

        prompt = (
            "Given this dialogue, propose exactly 3 short branching choices for the learner. "
            "Each should steer the next philosophical direction. Return one per line, no numbering.\n\n"
            f"Dialogue:\n{self._history_text(session)}"
        )
        raw = await self._run_agent(session.agents["Narrator"], prompt)
        lines = [line.strip("- ").strip() for line in raw.splitlines() if line.strip()]
        choices = lines[:3]
        if len(choices) < 3:
            choices.extend(
                [
                    "Ask about Socrates and his method",
                    "Shift to Plato and the theory of forms",
                    "Challenge Alberto: how is this useful today?",
                ][: 3 - len(choices)]
            )
        return choices

    async def start_story(self, request: StartStoryRequest) -> StorySession:
        session = StorySession(
            session_id=str(uuid.uuid4()),
            title=f"Sophie & Alberto in {request.era}",
            scene="",
            era=request.era,
            theme=request.theme,
            learner_age=request.learner_age,
            mode="ai" if self.api_key else "fallback",
        )
        self._init_agents(session)

        if session.mode == "ai":
            try:
                scene_prompt = (
                    f"Set the opening scene in {session.era}. Theme: {session.theme}. "
                    "Write 3-4 sentences with Sophie and Alberto entering naturally."
                )
                session.scene = await self._run_agent(session.agents["Narrator"], scene_prompt)

                sophie_open = await self._run_agent(
                    session.agents["Sophie"],
                    (
                        f"Scene:\n{session.scene}\n\n"
                        f"Open the dialogue with one sincere question connected to this theme: {session.theme}."
                    ),
                )
                session.transcript.append({"speaker": "Sophie", "message": sophie_open, "kind": "dialogue"})

                alberto_open = await self._run_agent(
                    session.agents["Alberto"],
                    (
                        f"Scene:\n{session.scene}\n\n"
                        f"Conversation so far:\n{self._history_text(session)}\n\n"
                        "Respond to Sophie and end with a short follow-up question."
                    ),
                )
                session.transcript.append({"speaker": "Alberto", "message": alberto_open, "kind": "dialogue"})
            except Exception:
                session.mode = "fallback"

        if session.mode == "fallback":
            session.scene = (
                f"In {session.era}, Sophie meets Alberto in a quiet courtyard where old stories and new ideas collide. "
                "They decide to trace how philosophy grew from wonder into disciplined questioning."
            )
            session.transcript.append(
                {"speaker": "Sophie", "message": self._fallback_line("Sophie", "opening"), "kind": "dialogue"}
            )
            session.transcript.append(
                {"speaker": "Alberto", "message": self._fallback_line("Alberto", "opening"), "kind": "dialogue"}
            )

        session.scene_image_url = self._generate_scene_image(
            scene=session.scene,
            title=session.title,
            era=session.era,
        )
        session.quote_entry = self._pick_quote("Socrates")
        session.choices = await self._generate_choices(session)
        session.turn_index = len(session.transcript)
        return session

    async def step_story(self, session: StorySession, steer: str) -> StorySession:
        if session.done:
            return session

        if session.mode == "ai":
            try:
                sophie_prompt = (
                    f"Scene:\n{session.scene}\n\n"
                    f"Conversation so far:\n{self._history_text(session)}\n\n"
                    f"User steering: {steer}\n"
                    "Respond as Sophie in 1-2 sentences with one concrete question."
                )
                sophie_line = await self._run_agent(session.agents["Sophie"], sophie_prompt)
                session.transcript.append({"speaker": "Sophie", "message": sophie_line, "kind": "dialogue"})

                alberto_prompt = (
                    f"Scene:\n{session.scene}\n\n"
                    f"Conversation so far:\n{self._history_text(session)}\n\n"
                    f"User steering: {steer}\n"
                    "Respond as Alberto in 2-3 sentences. Teach one concept and ask one short question."
                )
                alberto_line = await self._run_agent(session.agents["Alberto"], alberto_prompt)
                session.transcript.append({"speaker": "Alberto", "message": alberto_line, "kind": "dialogue"})

                should_interject = random.random() < 0.6
                if should_interject:
                    guest = self._choose_guest(steer)
                    self._ensure_guest_agent(session, guest)
                    guest_prompt = (
                        f"Scene:\n{session.scene}\n\n"
                        f"Conversation so far:\n{self._history_text(session)}\n\n"
                        "Interject with one idea that challenges or deepens the discussion."
                    )
                    guest_line = await self._run_agent(session.agents[guest], guest_prompt)
                    session.transcript.append(
                        {"speaker": guest, "message": guest_line, "kind": "interjection"}
                    )
                    session.guest_philosopher = guest
                    session.quote_entry = self._pick_quote(guest)

                narrator_prompt = (
                    f"Conversation so far:\n{self._history_text(session)}\n\n"
                    "Add one short narration sentence that marks historical progression and scene mood."
                )
                narrator_line = await self._run_agent(session.agents["Narrator"], narrator_prompt)
                session.transcript.append(
                    {"speaker": "Narrator", "message": narrator_line, "kind": "narration"}
                )
            except Exception:
                session.mode = "fallback"

        if session.mode == "fallback":
            session.transcript.append(
                {"speaker": "Sophie", "message": self._fallback_line("Sophie", steer), "kind": "dialogue"}
            )
            session.transcript.append(
                {"speaker": "Alberto", "message": self._fallback_line("Alberto", steer), "kind": "dialogue"}
            )

            guest = self._choose_guest(steer)
            session.transcript.append(
                {
                    "speaker": guest,
                    "message": f"From my view, {self._fallback_line('Alberto', steer).lower()}",
                    "kind": "interjection",
                }
            )
            session.guest_philosopher = guest
            session.quote_entry = self._pick_quote(guest)

            session.transcript.append(
                {
                    "speaker": "Narrator",
                    "message": self._fallback_line("Narrator", "scene shift"),
                    "kind": "narration",
                }
            )

        session.turn_index = len(session.transcript)
        session.done = session.turn_index >= 24
        session.choices = [] if session.done else await self._generate_choices(session)

        recent_context = " ".join(turn["message"] for turn in session.transcript[-4:])
        session.scene_image_url = self._generate_scene_image(
            scene=f"{session.scene} {recent_context}",
            title=session.title,
            era=session.era,
        )

        return session


engine = StoryEngine()
SESSIONS: Dict[str, StorySession] = {}


def _to_response(session: StorySession, error: Optional[str] = None) -> StoryStateResponse:
    quote_model = QuoteEntry(**session.quote_entry) if session.quote_entry else None
    turns = [Turn(**turn) for turn in session.transcript]
    return StoryStateResponse(
        session_id=session.session_id,
        title=session.title,
        scene=session.scene,
        scene_image_url=session.scene_image_url,
        agents=sorted(session.agents.keys()),
        transcript=turns,
        choices=session.choices,
        turn_index=session.turn_index,
        done=session.done,
        mode=session.mode,
        guest_philosopher=session.guest_philosopher,
        quote_entry=quote_model,
        error=error,
    )


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "Soren interactive philosophy story API"}


@app.get("/api/quotes", response_model=List[QuoteEntry])
def list_quotes() -> List[QuoteEntry]:
    entries: List[QuoteEntry] = []
    for philosopher, quotes in StoryEngine.QUOTE_BOOK.items():
        for quote in quotes:
            entries.append(QuoteEntry(philosopher=philosopher, quote=quote))
    return entries


@app.post("/api/story/start", response_model=StoryStateResponse)
async def start_story(request: StartStoryRequest) -> StoryStateResponse:
    session = await engine.start_story(request)
    SESSIONS[session.session_id] = session
    return _to_response(session)


@app.post("/api/story/step", response_model=StoryStateResponse)
async def step_story(request: StepStoryRequest) -> StoryStateResponse:
    session = SESSIONS.get(request.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    steer_parts: List[str] = []
    if request.choice:
        steer_parts.append(request.choice)
    if request.user_input:
        steer_parts.append(request.user_input)
    steer = " | ".join(steer_parts) if steer_parts else "Continue naturally"

    session = await engine.step_story(session, steer)
    return _to_response(session)


@app.get("/api/story/{session_id}", response_model=StoryStateResponse)
async def get_story(session_id: str) -> StoryStateResponse:
    session = SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return _to_response(session)
