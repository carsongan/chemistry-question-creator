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
            objs = u.get("objectives") or u["topics"]
            numbered = "\n".join(f"    {i+1}. {o}" for i, o in enumerate(objs))
            lines.append(f"- {u['name']}:\n{numbered}")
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

  phase_diagram:
    substance (string, e.g. "Water"), triple_point_T_K (float), triple_point_P_atm (float),
    critical_point_T_K (float), critical_point_P_atm (float),
    negative_fusion_slope (bool — true for water, false for most other substances)
    Best for: Unit 3 (States of Matter). Use real triple and critical point values.

  molecular_structure:
    smiles (string — valid SMILES notation), molecule_name (string)
    IMPORTANT: Use only valid, chemically correct SMILES. Double-check connectivity.
    Best for: Unit 9 (Bonding/Molecular Structure), Unit 10 (Organic/Biochemistry).

  galvanic_cell:
    anode_metal (string, e.g. "Zn"), anode_solution (string, e.g. "ZnSO₄(aq)"),
    cathode_metal (string, e.g. "Cu"), cathode_solution (string, e.g. "CuSO₄(aq)"),
    cell_voltage (float — E°cell in volts, use standard reduction potentials)
    Best for: Unit 7 (Oxidation-Reduction).

  orbital_diagram:
    element (string, e.g. "Carbon"), electron_count (integer)
    Best for: Unit 8 (Atomic Structure & Periodicity).

All numerical values must be chemically accurate and consistent with the question stem and answer.

VISUAL SELECTION RULE — match the visual type to the question's unit:
  Unit 3 (States of Matter)          → phase_diagram
  Unit 4 (Solutions)                 → titration_curve
  Unit 5 (Kinetics)                  → kinetics_plot or energy_diagram
  Unit 6 (Thermodynamics/Equilibrium)→ energy_diagram
  Unit 7 (Oxidation-Reduction)       → galvanic_cell
  Unit 8 (Atomic Structure)          → pes_spectrum or orbital_diagram
  Unit 9 (Bonding/Molecular)         → molecular_structure
  Unit 10 (Organic/Biochemistry)     → molecular_structure
Do NOT use pes_spectrum for Unit 9 or 10 questions. Do NOT use molecular_structure for Unit 8 questions.
"""

_VISUALS_SCHEMA = """,
    "graph_spec": {{"type": "titration_curve|pes_spectrum|energy_diagram|kinetics_plot|phase_diagram|molecular_structure|galvanic_cell|orbital_diagram", "params": {{...}}}}"""


def _allowed_unit_names(unit_keys: list[str]) -> list[str]:
    return [UNITS[k]["name"] for k in unit_keys if k in UNITS]


def _in_scope(q_unit: str, unit_keys: list[str]) -> bool:
    """Return True if the question's unit field plausibly matches a selected unit."""
    if not q_unit:
        return True
    q_lower = q_unit.lower()
    for k in unit_keys:
        u = UNITS.get(k, {})
        for field in ("name", "short"):
            val = u.get(field, "").lower()
            if q_lower in val or val in q_lower:
                return True
            # also check individual words (e.g. "Kinetics" inside "Kinetics" or "Bonding")
            for word in val.split("/"):
                if word.strip() and word.strip() in q_lower:
                    return True
    return False


def generate_mc(unit_keys: list[str], difficulty: str, count: int, visuals: bool = False) -> list[dict]:
    """Generate multiple choice questions. Returns list of question dicts."""
    topic_ctx = _build_topic_context(unit_keys)
    allowed_names = _allowed_unit_names(unit_keys)
    allowed_names_str = " | ".join(f'"{n}"' for n in allowed_names)
    diff_instr = _difficulty_instruction(difficulty)
    sample_excerpt = get_sample_excerpt(difficulty)
    style_block = (
        f"\nSTYLE REFERENCE (real USNCO exam examples — match this style, do NOT copy):\n{sample_excerpt}\n"
        if sample_excerpt else ""
    )
    visuals_block = _VISUALS_BLOCK if visuals else ""
    graph_spec_schema = _VISUALS_SCHEMA if visuals else ""

    prompt = f"""Generate {count} USNCO (US National Chemistry Olympiad) multiple choice questions.

ALLOWED UNITS (these {len(allowed_names)} unit(s) only — all others are forbidden):
{allowed_names_str}

TOPICS within the allowed units:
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
- SCOPE LOCK: every question must belong to one of the ALLOWED UNITS listed above. Do not write questions about stoichiometry, acid-base chemistry, titrations, kinetics, thermodynamics, equilibrium, or any other unit not listed as allowed.
- Set the "unit" field to the name of the allowed unit the question belongs to.
- For visual questions, follow the VISUAL SELECTION RULE above — choose the graph type that matches the question's unit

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
    "unit": "must be one of: {allowed_names_str}",
    "difficulty": "local|national"{graph_spec_schema}
  }},
  ...
]"""

    raw = _strip_fences(_call(prompt))
    questions = json.loads(raw)

    # Drop any questions that landed outside the selected units
    questions = [q for q in questions if _in_scope(q.get("unit", ""), unit_keys)]

    if visuals:
        questions = _verify_visual_questions(questions)
        from graph_generator import generate_image
        for q in questions:
            spec = q.pop("graph_spec", None)
            if spec:
                q["image_path"] = generate_image(spec)

    return questions


def _verify_visual_questions(questions: list[dict]) -> list[dict]:
    """Re-derive answers for graph questions from first principles and correct any errors."""
    visual_qs = [(i, q) for i, q in enumerate(questions) if q.get("graph_spec")]
    if not visual_qs:
        return questions

    checks = [
        {
            "index": i,
            "stem": q["stem"],
            "option_a": q["option_a"],
            "option_b": q["option_b"],
            "option_c": q["option_c"],
            "option_d": q["option_d"],
            "current_correct": q["correct"],
            "current_explanation": q["explanation"],
            "graph_spec": q["graph_spec"],
        }
        for i, q in visual_qs
    ]

    prompt = f"""You are a chemistry fact-checker. Each question below references a graph defined by exact numerical parameters. Re-derive the correct answer independently from those parameters, then check whether the stated answer is right.

Key formulas:
- energy_diagram: Ea(reverse) = activation_energy − product_energy. If product_energy is negative (exothermic), this means Ea(reverse) = activation_energy + |product_energy|. Do NOT drop the sign.
- kinetics_plot: 0th order [A]=A₀−kt, 1st order [A]=A₀·e^(−kt), 2nd order 1/[A]=1/A₀+kt
- titration_curve: equivalence when moles_acid = moles_base; pH at half-equivalence = pKa for weak acid
- pes_spectrum: verify peak binding energies and labels match the element's electron configuration
- phase_diagram: use the triple point and critical point coordinates to determine which phase region the substance occupies at the T and P mentioned in the question. Solid = high P / low T; gas = low P / high T; liquid = between the fusion and vaporization curves.
- molecular_structure: parse the SMILES to identify molecular formula, functional groups, degree of unsaturation, and key structural features. Verify the correct answer is chemically consistent with these.
- galvanic_cell: E°cell = E°cathode − E°anode (standard reduction potentials). Oxidation at anode (negative terminal), reduction at cathode (positive terminal). Electrons flow from anode to cathode through external circuit. Verify answer matches these relationships and the stated cell_voltage.
- orbital_diagram: fill orbitals in Aufbau order (1s 2s 2p 3s 3p 4s 3d 4p...) applying Hund's rule. Verify the correct answer matches the configuration for the given electron_count.

For each question, independently calculate the answer, compare to current_correct, and return the correct letter plus an accurate explanation. If the original answer was wrong, fix both.

Questions:
{json.dumps(checks, indent=2)}

Return a JSON array in the same order:
[
  {{
    "index": 0,
    "correct": "A",
    "explanation": "corrected or original explanation"
  }},
  ...
]"""

    raw = _strip_fences(_call(prompt))
    corrections = json.loads(raw)

    for c in corrections:
        idx = c["index"]
        questions[idx]["correct"] = c["correct"]
        questions[idx]["explanation"] = c["explanation"]

    return questions


def generate_questions(unit_keys: list[str], difficulty: str, count: int, visuals: bool = False) -> list[dict]:
    """Main entry point. Returns a flat list of MC question dicts."""
    return generate_mc(unit_keys, difficulty, count, visuals=visuals)
