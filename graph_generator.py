import uuid
import numpy as np
import matplotlib
matplotlib.use("Agg")  # non-interactive backend, must be set before importing pyplot
import matplotlib.pyplot as plt
from pathlib import Path

GENERATED_DIR = Path("static/generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

# Berkeley-inspired palette for graphs
_BLUE = "#003262"
_GOLD = "#FDB515"
_LIGHT = "#e8eef5"


def generate_image(graph_spec: dict) -> str | None:
    """Render a graph_spec dict to a PNG. Returns relative URL path or None on failure."""
    type_map = {
        "titration_curve": _titration_curve,
        "pes_spectrum":    _pes_spectrum,
        "energy_diagram":  _energy_diagram,
        "kinetics_plot":   _kinetics_plot,
    }
    fn = type_map.get(graph_spec.get("type"))
    if not fn:
        return None
    try:
        return fn(graph_spec.get("params", {}))
    except Exception:
        return None


def _save(fig) -> str:
    fname = f"{uuid.uuid4().hex}.png"
    path = GENERATED_DIR / fname
    fig.savefig(path, dpi=120, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return f"static/generated/{fname}"


# ---------------------------------------------------------------------------
# Titration curve
# ---------------------------------------------------------------------------

def _titration_curve(params: dict) -> str:
    is_weak = params.get("is_weak_acid", True)
    pKa = float(params.get("pKa", 4.75))
    Ca = float(params.get("acid_conc", 0.1))
    Va = float(params.get("acid_vol_ml", 25.0))
    Cb = float(params.get("titrant_conc", 0.1))

    # Equivalence volume
    Veq = Ca * Va / Cb
    x = np.linspace(0, Veq * 1.6, 500)
    pH = np.zeros_like(x)

    for i, Vb in enumerate(x):
        moles_b = Cb * Vb / 1000
        moles_a = Ca * Va / 1000
        if not is_weak:
            # Strong acid / strong base
            if Vb < Veq:
                excess_acid = moles_a - moles_b
                conc = excess_acid / ((Va + Vb) / 1000)
                pH[i] = -np.log10(max(conc, 1e-14))
            elif Vb == Veq:
                pH[i] = 7.0
            else:
                excess_base = moles_b - moles_a
                conc = excess_base / ((Va + Vb) / 1000)
                pOH = -np.log10(max(conc, 1e-14))
                pH[i] = 14 - pOH
        else:
            # Weak acid / strong base (Henderson-Hasselbalch)
            if Vb == 0:
                Ka = 10 ** (-pKa)
                conc = Ca
                pH[i] = 0.5 * (pKa - np.log10(max(conc, 1e-14)))
            elif Vb < Veq:
                moles_conj = moles_b
                moles_acid = moles_a - moles_b
                pH[i] = pKa + np.log10(moles_conj / max(moles_acid, 1e-14))
            elif abs(Vb - Veq) < 0.01:
                # At equivalence: hydrolysis of conjugate base
                conc_cb = moles_a / ((Va + Vb) / 1000)
                Kb = 1e-14 / (10 ** (-pKa))
                pOH = 0.5 * (-np.log10(Kb) - np.log10(max(conc_cb, 1e-14)))
                pH[i] = 14 - pOH
            else:
                excess_base = moles_b - moles_a
                conc = excess_base / ((Va + Vb) / 1000)
                pOH = -np.log10(max(conc, 1e-14))
                pH[i] = 14 - pOH
        pH[i] = np.clip(pH[i], 0, 14)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(x, pH, color=_BLUE, linewidth=2)
    ax.axvline(Veq, color=_GOLD, linestyle="--", linewidth=1.2, label=f"Equiv. pt ({Veq:.1f} mL)")
    ax.set_xlabel("Volume NaOH added (mL)", fontsize=9)
    ax.set_ylabel("pH", fontsize=9)
    ax.set_ylim(0, 14)
    ax.set_xlim(0, x[-1])
    ax.set_title("Titration Curve", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# PES spectrum
# ---------------------------------------------------------------------------

def _pes_spectrum(params: dict) -> str:
    element = params.get("element", "")
    peaks = params.get("peaks", [])
    if not peaks:
        raise ValueError("No peaks provided")

    energies = [float(p["binding_energy"]) for p in peaks]
    heights = [float(p["relative_height"]) for p in peaks]
    labels = [str(p.get("label", "")) for p in peaks]

    # Build x axis (reversed: high → low binding energy)
    x_min = min(energies) * 0.5
    x_max = max(energies) * 1.3
    x = np.linspace(x_min, x_max, 2000)
    y = np.zeros_like(x)

    sigma = (x_max - x_min) * 0.012  # Gaussian broadening width
    for e, h in zip(energies, heights):
        y += h * np.exp(-0.5 * ((x - e) / sigma) ** 2)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(x, y, color=_BLUE, linewidth=1.8)
    ax.fill_between(x, y, alpha=0.15, color=_BLUE)
    ax.set_xlim(x_max, x_min)  # reversed x-axis
    ax.set_xlabel("Binding Energy (eV)", fontsize=9)
    ax.set_ylabel("Relative Intensity", fontsize=9)
    title = f"PES Spectrum{' — ' + element if element else ''}"
    ax.set_title(title, fontsize=10, fontweight="bold")
    ax.set_yticks([])

    # Label each peak
    for e, h, lbl in zip(energies, heights, labels):
        if lbl:
            ax.annotate(lbl, xy=(e, h), xytext=(e, h + max(heights) * 0.08),
                        ha="center", fontsize=8, color=_BLUE, fontweight="bold",
                        arrowprops=dict(arrowstyle="-", color=_BLUE, lw=0.8))

    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# Energy / reaction coordinate diagram
# ---------------------------------------------------------------------------

def _energy_diagram(params: dict) -> str:
    E_r = float(params.get("reactant_energy", 0))
    E_p = float(params.get("product_energy", -40))
    Ea = float(params.get("activation_energy", 80))
    r_label = params.get("reactant_label", "Reactants")
    p_label = params.get("product_label", "Products")

    E_ts = E_r + Ea  # transition state energy

    # Build a smooth curve using two logistic (sigmoid) segments joined at the TS
    x = np.linspace(0, 1, 300)

    def sigmoid(t, center, steepness):
        return 1 / (1 + np.exp(-steepness * (t - center)))

    # Rise from E_r to E_ts (first half), fall from E_ts to E_p (second half)
    rise = E_r + (E_ts - E_r) * sigmoid(x, 0.35, 14)
    fall = E_ts + (E_p - E_ts) * sigmoid(x, 0.65, 14)
    # Blend: use rise for left half, fall for right half, smooth join at peak
    blend = sigmoid(x, 0.5, 20)
    y = (1 - blend) * rise + blend * fall

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(x, y, color=_BLUE, linewidth=2.2)

    # Plateau shading
    ax.axhline(E_r, xmin=0, xmax=0.15, color=_BLUE, linewidth=1.5, linestyle="--", alpha=0.4)
    ax.axhline(E_p, xmin=0.85, xmax=1.0, color=_BLUE, linewidth=1.5, linestyle="--", alpha=0.4)

    # Ea arrow
    ax.annotate("", xy=(0.5, E_ts), xytext=(0.5, E_r),
                arrowprops=dict(arrowstyle="<->", color=_GOLD, lw=1.5))
    ax.text(0.52, (E_r + E_ts) / 2, f"Eₐ = {Ea:.0f} kJ/mol",
            fontsize=8, color=_GOLD, fontweight="bold")

    # ΔH arrow
    dH = E_p - E_r
    ax.annotate("", xy=(0.85, E_p), xytext=(0.85, E_r),
                arrowprops=dict(arrowstyle="<->", color="#555", lw=1.2))
    sign = "+" if dH >= 0 else ""
    ax.text(0.87, (E_r + E_p) / 2, f"ΔH = {sign}{dH:.0f} kJ/mol",
            fontsize=8, color="#444")

    ax.set_xticks([0.05, 0.95])
    ax.set_xticklabels([r_label, p_label], fontsize=9)
    ax.set_ylabel("Potential Energy (kJ/mol)", fontsize=9)
    ax.set_title("Reaction Energy Diagram", fontsize=10, fontweight="bold")
    ax.set_xlim(-0.05, 1.1)
    ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# Kinetics plot
# ---------------------------------------------------------------------------

def _kinetics_plot(params: dict) -> str:
    order = int(params.get("order", 1))
    A0 = float(params.get("initial_concentration", 1.0))
    k = float(params.get("rate_constant", 0.1))
    t_max = float(params.get("time_max", 30.0))

    t = np.linspace(0, t_max, 300)

    if order == 0:
        A = np.maximum(A0 - k * t, 0)
        ylabel = "[A] (M)"
    elif order == 1:
        A = A0 * np.exp(-k * t)
        ylabel = "[A] (M)"
    else:  # second order
        A = A0 / (1 + k * A0 * t)
        ylabel = "[A] (M)"

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(t, A, color=_BLUE, linewidth=2)
    ax.fill_between(t, A, alpha=0.1, color=_BLUE)
    ax.set_xlabel("Time (s)", fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    order_names = {0: "Zero", 1: "First", 2: "Second"}
    ax.set_title(f"{order_names.get(order, '')} Order Kinetics", fontsize=10, fontweight="bold")
    ax.set_xlim(0, t_max)
    ax.set_ylim(0, A0 * 1.1)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return _save(fig)
