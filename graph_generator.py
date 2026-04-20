import uuid
import numpy as np
import matplotlib
matplotlib.use("Agg")  # non-interactive backend, must be set before importing pyplot
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

GENERATED_DIR = Path("static/generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

# Berkeley-inspired palette for graphs
_BLUE = "#003262"
_GOLD = "#FDB515"
_LIGHT = "#e8eef5"

# Aufbau filling order: (subshell_label, n_orbitals)
_AUFBAU = [
    ("1s", 1), ("2s", 1), ("2p", 3), ("3s", 1), ("3p", 3),
    ("4s", 1), ("3d", 5), ("4p", 3), ("5s", 1), ("4d", 5),
    ("5p", 3), ("6s", 1),
]


def generate_image(graph_spec: dict) -> str | None:
    """Render a graph_spec dict to a PNG. Returns relative URL path or None on failure."""
    type_map = {
        "titration_curve":     _titration_curve,
        "pes_spectrum":        _pes_spectrum,
        "energy_diagram":      _energy_diagram,
        "kinetics_plot":       _kinetics_plot,
        "phase_diagram":       _phase_diagram,
        "molecular_structure": _molecular_structure,
        "galvanic_cell":       _galvanic_cell,
        "orbital_diagram":     _orbital_diagram,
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

    Veq = Ca * Va / Cb
    x = np.linspace(0, Veq * 1.6, 500)
    pH = np.zeros_like(x)

    for i, Vb in enumerate(x):
        moles_b = Cb * Vb / 1000
        moles_a = Ca * Va / 1000
        if not is_weak:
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
            if Vb == 0:
                pH[i] = 0.5 * (pKa - np.log10(max(Ca, 1e-14)))
            elif Vb < Veq:
                moles_conj = moles_b
                moles_acid = moles_a - moles_b
                pH[i] = pKa + np.log10(moles_conj / max(moles_acid, 1e-14))
            elif abs(Vb - Veq) < 0.01:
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

    x_min = min(energies) * 0.5
    x_max = max(energies) * 1.3
    x = np.linspace(x_min, x_max, 2000)
    y = np.zeros_like(x)

    sigma = (x_max - x_min) * 0.012
    for e, h in zip(energies, heights):
        y += h * np.exp(-0.5 * ((x - e) / sigma) ** 2)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(x, y, color=_BLUE, linewidth=1.8)
    ax.fill_between(x, y, alpha=0.15, color=_BLUE)
    ax.set_xlim(x_max, x_min)
    ax.set_xlabel("Binding Energy (eV)", fontsize=9)
    ax.set_ylabel("Relative Intensity", fontsize=9)
    title = f"PES Spectrum{' — ' + element if element else ''}"
    ax.set_title(title, fontsize=10, fontweight="bold")
    ax.set_yticks([])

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

    E_ts = E_r + Ea

    x = np.linspace(0, 1, 300)

    def sigmoid(t, center, steepness):
        return 1 / (1 + np.exp(-steepness * (t - center)))

    rise = E_r + (E_ts - E_r) * sigmoid(x, 0.35, 14)
    fall = E_ts + (E_p - E_ts) * sigmoid(x, 0.65, 14)
    blend = sigmoid(x, 0.5, 20)
    y = (1 - blend) * rise + blend * fall

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(x, y, color=_BLUE, linewidth=2.2)
    ax.axhline(E_r, xmin=0, xmax=0.15, color=_BLUE, linewidth=1.5, linestyle="--", alpha=0.4)
    ax.axhline(E_p, xmin=0.85, xmax=1.0, color=_BLUE, linewidth=1.5, linestyle="--", alpha=0.4)

    ax.annotate("", xy=(0.5, E_ts), xytext=(0.5, E_r),
                arrowprops=dict(arrowstyle="<->", color=_GOLD, lw=1.5))
    ax.text(0.52, (E_r + E_ts) / 2, f"Eₐ = {Ea:.0f} kJ/mol",
            fontsize=8, color=_GOLD, fontweight="bold")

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
    elif order == 1:
        A = A0 * np.exp(-k * t)
    else:
        A = A0 / (1 + k * A0 * t)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(t, A, color=_BLUE, linewidth=2)
    ax.fill_between(t, A, alpha=0.1, color=_BLUE)
    ax.set_xlabel("Time (s)", fontsize=9)
    ax.set_ylabel("[A] (M)", fontsize=9)
    order_names = {0: "Zero", 1: "First", 2: "Second"}
    ax.set_title(f"{order_names.get(order, '')} Order Kinetics", fontsize=10, fontweight="bold")
    ax.set_xlim(0, t_max)
    ax.set_ylim(0, A0 * 1.1)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# Phase diagram
# ---------------------------------------------------------------------------

def _phase_diagram(params: dict) -> str:
    substance = params.get("substance", "")
    T_tp = float(params.get("triple_point_T_K", 273.16))
    P_tp = float(params.get("triple_point_P_atm", 0.006))
    T_cp = float(params.get("critical_point_T_K", 647.0))
    P_cp = float(params.get("critical_point_P_atm", 218.0))
    neg_slope = bool(params.get("negative_fusion_slope", False))

    T_min = T_tp * 0.35
    T_max = T_cp * 1.25
    T_range = T_max - T_min
    P_plot_min = P_tp * 0.008
    P_plot_max = P_cp * 6.0

    fig, ax = plt.subplots(figsize=(5, 3.5))

    # Sublimation curve: power law from (T_min, P_plot_min) → (T_tp, P_tp)
    T_sub = np.linspace(T_min, T_tp, 200)
    exp_sub = np.log(P_tp / P_plot_min) / np.log(T_tp / T_min)
    P_sub = P_plot_min * (T_sub / T_min) ** exp_sub
    ax.plot(T_sub, P_sub, color=_BLUE, lw=2)

    # Vaporization curve: power law from (T_tp, P_tp) → (T_cp, P_cp)
    T_vap = np.linspace(T_tp, T_cp, 200)
    exp_vap = np.log(P_cp / P_tp) / np.log(T_cp / T_tp)
    P_vap = P_tp * (T_vap / T_tp) ** exp_vap
    ax.plot(T_vap, P_vap, color=_BLUE, lw=2)

    # Fusion curve: nearly vertical, slope exaggerated for visual clarity
    P_fus = np.linspace(P_tp, P_plot_max * 0.80, 200)
    slope_dT = (-0.045 if neg_slope else 0.035) * T_range
    T_fus = T_tp + slope_dT * (P_fus - P_tp) / P_plot_max
    mask = (T_fus >= T_min) & (T_fus <= T_max)
    ax.plot(T_fus[mask], P_fus[mask], color=_BLUE, lw=2)

    # Triple point
    ax.plot(T_tp, P_tp, "o", color=_GOLD, markersize=7, zorder=5)
    ax.annotate(
        f"Triple pt\n({T_tp:.2f} K, {P_tp:.4f} atm)",
        xy=(T_tp, P_tp),
        xytext=(T_tp + T_range * 0.10, P_tp * 0.12),
        fontsize=6.5, color=_GOLD, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=_GOLD, lw=0.8),
    )

    # Critical point
    ax.plot(T_cp, P_cp, "s", color=_GOLD, markersize=7, zorder=5)
    ax.annotate(
        f"Critical pt\n({T_cp:.0f} K, {P_cp:.0f} atm)",
        xy=(T_cp, P_cp),
        xytext=(T_cp - T_range * 0.32, P_cp * 3.5),
        fontsize=6.5, color=_GOLD, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=_GOLD, lw=0.8),
    )

    # Region labels in axis-fraction coordinates (safe for any log scale)
    ax.text(0.14, 0.72, "SOLID", transform=ax.transAxes, fontsize=9,
            color=_BLUE, fontweight="bold", alpha=0.75, ha="center")
    ax.text(0.78, 0.16, "GAS", transform=ax.transAxes, fontsize=9,
            color=_BLUE, fontweight="bold", alpha=0.75, ha="center")
    ax.text(0.68, 0.68, "LIQUID", transform=ax.transAxes, fontsize=9,
            color=_BLUE, fontweight="bold", alpha=0.75, ha="center")

    # 1 atm reference
    ax.axhline(1.0, color="gray", linestyle=":", lw=1, alpha=0.55, label="1 atm")

    ax.set_yscale("log")
    ax.set_xlabel("Temperature (K)", fontsize=9)
    ax.set_ylabel("Pressure (atm)", fontsize=9)
    title = f"Phase Diagram{' — ' + substance if substance else ''}"
    ax.set_title(title, fontsize=10, fontweight="bold")
    ax.set_xlim(T_min, T_max)
    ax.set_ylim(P_plot_min, P_plot_max)
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(True, alpha=0.18, which="both")
    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# Molecular structure (RDKit)
# ---------------------------------------------------------------------------

def _molecular_structure(params: dict) -> str:
    from rdkit import Chem
    from rdkit.Chem import Draw

    smiles = params.get("smiles", "")
    name = params.get("molecule_name", "")

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")

    pil_img = Draw.MolToImage(mol, size=(420, 300))
    img_array = np.array(pil_img)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.imshow(img_array)
    ax.axis("off")
    if name:
        ax.set_title(name, fontsize=10, fontweight="bold", color=_BLUE, pad=6)
    fig.tight_layout(pad=0.3)
    return _save(fig)


# ---------------------------------------------------------------------------
# Galvanic cell schematic
# ---------------------------------------------------------------------------

def _galvanic_cell(params: dict) -> str:
    anode_metal = params.get("anode_metal", "Zn")
    anode_soln = params.get("anode_solution", "ZnSO\u2084(aq)")
    cathode_metal = params.get("cathode_metal", "Cu")
    cathode_soln = params.get("cathode_solution", "CuSO\u2084(aq)")
    E_cell = float(params.get("cell_voltage", 0.0))

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.axis("off")

    # Beaker geometry
    lx, ly, bw, bh = 0.5, 0.8, 3.6, 3.2
    rx = 5.9

    # Left beaker (anode) — open-top U shape
    ax.plot([lx, lx, lx + bw, lx + bw],
            [ly + bh, ly, ly, ly + bh], color="#333", lw=2)
    ax.add_patch(mpatches.Rectangle(
        (lx, ly), bw, bh * 0.62,
        facecolor="#cde4f5", edgecolor="none", alpha=0.55))

    # Right beaker (cathode)
    ax.plot([rx, rx, rx + bw, rx + bw],
            [ly + bh, ly, ly, ly + bh], color="#333", lw=2)
    ax.add_patch(mpatches.Rectangle(
        (rx, ly), bw, bh * 0.62,
        facecolor="#c7ead5", edgecolor="none", alpha=0.55))

    # Electrodes
    elec_L = lx + bw * 0.42
    elec_R = rx + bw * 0.58
    wire_top = ly + bh + 0.55

    ax.plot([elec_L, elec_L], [ly + 0.25, wire_top],
            color="#888", lw=7, solid_capstyle="butt")
    ax.plot([elec_R, elec_R], [ly + 0.25, wire_top],
            color="#b87333", lw=7, solid_capstyle="butt")

    # Salt bridge (horizontal tube between beakers at mid-beaker height)
    sb_y0 = ly + bh * 0.30
    sb_y1 = ly + bh * 0.58
    ax.add_patch(mpatches.FancyBboxPatch(
        (lx + bw, sb_y0), rx - (lx + bw), sb_y1 - sb_y0,
        boxstyle="square,pad=0", facecolor="#f5f0dc",
        edgecolor="#888", lw=1.5))
    ax.text((lx + bw + rx) / 2, (sb_y0 + sb_y1) / 2,
            "Salt Bridge", ha="center", va="center", fontsize=7, color="#555")

    # External wire (three-segment path: up left → across top → down right)
    wire_y = wire_top + 0.75
    ax.plot([elec_L, elec_L, elec_R, elec_R],
            [wire_top, wire_y, wire_y, wire_top], color="#333", lw=1.5)

    # Electron-flow arrow
    mid_x = (elec_L + elec_R) / 2
    ax.annotate("", xy=(mid_x + 0.9, wire_y),
                xytext=(mid_x - 0.9, wire_y),
                arrowprops=dict(arrowstyle="->", color="#333", lw=1.5))
    ax.text(mid_x, wire_y + 0.15, "e\u207b",
            ha="center", va="bottom", fontsize=9, fontweight="bold", color="#333")

    # E°cell label (top-center)
    ax.text(5.0, wire_y + 0.52,
            f"E\u00b0cell = {E_cell:+.2f} V",
            ha="center", va="bottom", fontsize=9, fontweight="bold", color=_GOLD,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                      edgecolor=_GOLD, lw=1.5))

    # Metal labels above electrodes
    ax.text(elec_L, wire_top + 0.08, anode_metal,
            ha="center", va="bottom", fontsize=9, fontweight="bold", color="#444")
    ax.text(elec_R, wire_top + 0.08, cathode_metal,
            ha="center", va="bottom", fontsize=9, fontweight="bold", color="#444")

    # Anode / cathode labels (below beakers)
    ax.text(lx + bw / 2, ly - 0.05, "Anode (\u2212)\nOxidation",
            ha="center", va="top", fontsize=8, fontweight="bold", color="#c0392b")
    ax.text(rx + bw / 2, ly - 0.05, "Cathode (+)\nReduction",
            ha="center", va="top", fontsize=8, fontweight="bold", color="#27ae60")

    # Solution labels
    ax.text(lx + bw / 2, ly + bh * 0.28, anode_soln,
            ha="center", va="center", fontsize=8, color="#2c3e50")
    ax.text(rx + bw / 2, ly + bh * 0.28, cathode_soln,
            ha="center", va="center", fontsize=8, color="#2c3e50")

    fig.tight_layout()
    return _save(fig)


# ---------------------------------------------------------------------------
# Orbital filling diagram
# ---------------------------------------------------------------------------

def _fill_electrons(electron_count: int) -> list[tuple]:
    """Return rows of (label, n_orbitals, [state, ...]) following Aufbau + Hund's rule.
    State values per orbital: '' (empty), 'up' (one electron), 'both' (two electrons)."""
    rows = []
    remaining = electron_count
    for label, n_orb in _AUFBAU:
        if remaining <= 0:
            break
        here = min(remaining, 2 * n_orb)
        remaining -= here
        up_count = min(here, n_orb)
        pair_count = here - up_count
        orbitals = []
        for i in range(n_orb):
            if i < pair_count:
                orbitals.append("both")
            elif i < up_count:
                orbitals.append("up")
            else:
                orbitals.append("")
        rows.append((label, n_orb, orbitals))
    return rows


def _orbital_diagram(params: dict) -> str:
    element = params.get("element", "")
    electron_count = int(params.get("electron_count", 1))

    rows = _fill_electrons(electron_count)
    n_rows = len(rows)

    ROW_H = 1.0    # vertical spacing per row (data units)
    BOX_W = 0.10   # box width (x units 0–1)
    BOX_H = 0.65   # box height
    BOX_X0 = 0.30  # x origin for first box
    BOX_GAP = 0.015

    fig_height = max(3.5, n_rows * 0.75 + 1.2)
    fig, ax = plt.subplots(figsize=(5, fig_height))
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.9, n_rows * ROW_H)
    ax.axis("off")

    for i, (label, n_orb, orbitals) in enumerate(rows):
        y_center = i * ROW_H
        box_y = y_center - BOX_H / 2

        ax.text(BOX_X0 - 0.04, y_center, label,
                ha="right", va="center", fontsize=9,
                fontweight="bold", color=_BLUE)

        for j, state in enumerate(orbitals):
            bx = BOX_X0 + j * (BOX_W + BOX_GAP)
            ax.add_patch(mpatches.Rectangle(
                (bx, box_y), BOX_W, BOX_H,
                fill=False, edgecolor="#333", linewidth=1.5))
            cx = bx + BOX_W / 2

            if state == "up":
                ax.annotate("",
                    xy=(cx, box_y + BOX_H * 0.82),
                    xytext=(cx, box_y + BOX_H * 0.18),
                    arrowprops=dict(arrowstyle="->", color=_BLUE, lw=1.3))
            elif state == "both":
                ax.annotate("",
                    xy=(cx - 0.017, box_y + BOX_H * 0.82),
                    xytext=(cx - 0.017, box_y + BOX_H * 0.18),
                    arrowprops=dict(arrowstyle="->", color=_BLUE, lw=1.3))
                ax.annotate("",
                    xy=(cx + 0.017, box_y + BOX_H * 0.18),
                    xytext=(cx + 0.017, box_y + BOX_H * 0.82),
                    arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.3))

    # Build configuration string for title
    config_parts = []
    for label, _, orbitals in rows:
        count = sum(2 if s == "both" else (1 if s == "up" else 0) for s in orbitals)
        if count:
            config_parts.append(f"{label}{count}")
    config_str = " ".join(config_parts)
    title = f"{element}  [{config_str}]" if element else f"[{config_str}]"
    ax.set_title(title, fontsize=9, fontweight="bold", color=_BLUE, pad=8)

    fig.tight_layout()
    return _save(fig)
