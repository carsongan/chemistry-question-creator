import json
import os
import re

import anthropic
from dotenv import load_dotenv

from usnco_units import UNITS
from sample_loader import get_sample_excerpt

load_dotenv()

_client = None

_SYSTEM = """You are an expert chemistry competition coach with deep knowledge of USNCO (US National Chemistry Olympiad) exams.
You write questions that are accurate, unambiguous, and match the style and difficulty of real USNCO exams.
You always respond with valid JSON only — no markdown fences, no explanation."""


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


def _call(prompt: str) -> str:
    client = _get_client()
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=8192,
        system=_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text


def _strip_fences(text: str) -> str:
    text = re.sub(r"^```(?:json)?\s*", "", text.strip())
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _build_topic_context(unit_keys: list[str]) -> str:
    lines = []
    for key in unit_keys:
        u = UNITS.get(key)
        if u:
            topics = ", ".join(u["topics"])
            lines.append(f"- {u['name']}: {topics}")
    return "\n".join(lines)


def _difficulty_instruction(difficulty: str) -> str:
    if difficulty == "local":
        return (
            "Local exam level (USNCO Part I style): questions test single concepts, "
            "straightforward calculations, and direct recall. Each question should be "
            "solvable in about 1–2 minutes by a well-prepared high school student."
        )
    return (
        "National exam level: questions require multi-step reasoning, integration of "
        "two or more concepts, and deeper conceptual understanding. Expect challenging "
        "calculations and subtle conceptual distinctions. Each question may take 2–4 minutes."
    )


_VISUALS_BLOCK = """
VISUAL QUESTIONS:
Some questions should include a graph or diagram the student must interpret. For these,
add an optional "graph_spec" field. Omit it entirely for text-only questions.
Aim for roughly 1 visual per 3 questions. The stem must say "the graph shown" or
"the diagram above" to reference the image.

Supported graph types and required params:

  titration_curve:
    is_weak_acid (bool), pKa (float — only if is_weak_acid is true),
    acid_conc (M, float), acid_vol_ml (float), titrant_conc (M, float)

  pes_spectrum:
    element (string, e.g. "Sodium"),
    peaks (array of objects: binding_energy in eV, relative_height int 1-10, label string)
    — Use real binding energies for the element. Include all occupied subshells.

  energy_diagram:
    reactant_energy (set to 0), product_energy (kJ/mol relative to reactant, negative = exothermic),
    activation_energy (kJ/mol above reactant), reactant_label (string), product_label (string)

  kinetics_plot:
    order (integer: 0, 1, or 2), initial_concentration (M), rate_constant (float), time_max (float)

All numerical values must be chemically accurate and consistent with the question stem and answer.
"""

_VISUALS_SCHEMA = """,
    "graph_spec": {{"type": "titration_curve|pes_spectrum|energy_diagram|kinetics_plot", "params": {{...}}}}"""


def generate_mc(unit_keys: list[str], difficulty: str, count: int, visuals: bool = False) -> list[dict]:
    """Generate multiple choice questions. Returns list of question dicts."""
    topic_ctx = _build_topic_context(unit_keys)
    diff_instr = _difficulty_instruction(difficulty)
    sample_excerpt = get_sample_excerpt(difficulty)
    style_block = (
        f"\nSTYLE REFERENCE (real USNCO exam examples — match this style, do NOT copy):\n{sample_excerpt}\n"
        if sample_excerpt else ""
    )
    visuals_block = _VISUALS_BLOCK if visuals else ""
    graph_spec_schema = _VISUALS_SCHEMA if visuals else ""

    prompt = f"""Generate {count} USNCO (US National Chemistry Olympiad) multiple choice questions.

UNITS/TOPICS TO DRAW FROM:
{topic_ctx}

DIFFICULTY: {diff_instr}
{style_block}{visuals_block}
RULES:
- Each question has exactly 4 options (A, B, C, D)
- Only one correct answer
- Distractors should reflect common student misconceptions
- Include at least one quantitative (calculation) question per 3 questions
- Vary the topics — do not repeat the same concept twice in a row
- Questions should feel like they belong on a real USNCO exam

Return a JSON array of exactly {count} objects:
[
  {{
    "type": "mc",
    "stem": "full question text here",
    "option_a": "...",
    "option_b": "...",
    "option_c": "...",
    "option_d": "...",
    "correct": "A",
    "explanation": "2-3 sentence explanation of why the correct answer is right and why the main distractor is wrong",
    "unit": "short unit name (e.g. Kinetics, Thermodynamics)",
    "difficulty": "local|national"{graph_spec_schema}
  }},
  ...
]"""

    raw = _strip_fences(_call(prompt))
    questions = json.loads(raw)

    if visuals:
        from graph_generator import generate_image
        for q in questions:
            spec = q.pop("graph_spec", None)
            if spec:
                q["image_path"] = generate_image(spec)

    return questions


def generate_questions(unit_keys: list[str], difficulty: str, count: int, visuals: bool = False) -> list[dict]:
    """Main entry point. Returns a flat list of MC question dicts."""
    return generate_mc(unit_keys, difficulty, count, visuals=visuals)
