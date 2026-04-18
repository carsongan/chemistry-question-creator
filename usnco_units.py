# USNCO (US National Chemistry Olympiad) Topics

UNITS = {
    "1": {
        "name": "Stoichiometry and Solutions",
        "short": "Stoichiometry/Solutions",
        "q_range": "1–6",
        "topics": [
            "Molar mass and mole calculations",
            "Balancing chemical equations",
            "Limiting reagents and percent yield",
            "Empirical and molecular formulas",
            "Solution concentration (molarity, molality, mole fraction)",
            "Dilutions and solution stoichiometry",
            "Colligative properties (boiling point elevation, freezing point depression, osmotic pressure)",
        ],
    },
    "2": {
        "name": "Descriptive Chemistry and Laboratory",
        "short": "Descriptive/Laboratory",
        "q_range": "7–12",
        "topics": [
            "Properties and reactions of representative elements",
            "Periodic trends in element reactivity",
            "Common inorganic reactions (acid-base, precipitation, redox)",
            "Flame tests and qualitative analysis",
            "Lab techniques and safety",
            "Identifying reaction products from observations",
            "Chemistry of element groups (halogens, alkali metals, transition metals)",
        ],
    },
    "3": {
        "name": "States of Matter",
        "short": "States of Matter",
        "q_range": "13–18",
        "topics": [
            "Kinetic molecular theory",
            "Gas laws (Boyle's, Charles's, combined, Avogadro's)",
            "Ideal gas law (PV = nRT)",
            "Dalton's law of partial pressures",
            "Real gases and van der Waals equation",
            "Phase diagrams and phase transitions",
            "Intermolecular forces and properties of liquids and solids",
            "Types of crystalline solids",
        ],
    },
    "4": {
        "name": "Thermodynamics",
        "short": "Thermodynamics",
        "q_range": "19–24",
        "topics": [
            "Endothermic and exothermic processes",
            "Enthalpy of reaction (ΔH) and calorimetry",
            "Hess's law and standard enthalpies of formation",
            "Bond dissociation energies",
            "Entropy (ΔS) and the second law of thermodynamics",
            "Gibbs free energy (ΔG = ΔH − TΔS) and spontaneity",
            "Relationship between ΔG° and equilibrium constant",
        ],
    },
    "5": {
        "name": "Kinetics",
        "short": "Kinetics",
        "q_range": "25–30",
        "topics": [
            "Reaction rate definition and measurement",
            "Rate laws and reaction order",
            "Integrated rate laws (zero, first, second order)",
            "Half-life calculations",
            "Activation energy and collision theory",
            "Arrhenius equation and temperature dependence",
            "Reaction mechanisms and rate-determining step",
            "Catalysis (homogeneous and heterogeneous)",
        ],
    },
    "6": {
        "name": "Equilibrium",
        "short": "Equilibrium",
        "q_range": "31–36",
        "topics": [
            "Equilibrium constant expressions (Kc, Kp)",
            "Relationship between Kp and Kc",
            "ICE tables and equilibrium calculations",
            "Reaction quotient (Q) and direction of reaction",
            "Le Chatelier's principle",
            "Solubility equilibria (Ksp) and the common ion effect",
            "Acid-base equilibria (Ka, Kb) and pH calculations",
            "Buffer solutions and Henderson-Hasselbalch equation",
        ],
    },
    "7": {
        "name": "Oxidation-Reduction",
        "short": "Oxidation-Reduction",
        "q_range": "37–42",
        "topics": [
            "Oxidation state assignment",
            "Identifying oxidizing and reducing agents",
            "Balancing redox equations (half-reaction method, acidic and basic conditions)",
            "Galvanic (voltaic) cells and cell notation",
            "Standard reduction potentials and cell potential (E°cell)",
            "Relationship between ΔG°, E°cell, and K",
            "Nernst equation",
            "Electrolytic cells and Faraday's laws",
        ],
    },
    "8": {
        "name": "Atomic Structure and Periodicity",
        "short": "Atomic Structure/Periodicity",
        "q_range": "43–48",
        "topics": [
            "Atomic models and subatomic particles",
            "Electromagnetic radiation and the quantum model",
            "Quantum numbers and orbital shapes",
            "Electron configurations (including exceptions)",
            "Periodic trends: atomic radius, ionic radius, ionization energy, electron affinity, electronegativity",
            "Photoelectron spectroscopy (PES)",
            "Periodic table organization and element classification",
        ],
    },
    "9": {
        "name": "Bonding and Molecular Structure",
        "short": "Bonding/Molecular Structure",
        "q_range": "49–54",
        "topics": [
            "Types of chemical bonds: ionic, covalent, metallic",
            "Lewis structures and formal charge",
            "Resonance and delocalization",
            "VSEPR theory and molecular geometry",
            "Orbital hybridization (sp, sp², sp³, sp³d, sp³d²)",
            "Sigma and pi bonds",
            "Molecular polarity and dipole moments",
            "Intermolecular forces: London dispersion, dipole-dipole, hydrogen bonding",
        ],
    },
    "10": {
        "name": "Organic Chemistry and Biochemistry",
        "short": "Organic/Biochemistry",
        "q_range": "55–60",
        "topics": [
            "Nomenclature of organic compounds (IUPAC)",
            "Functional groups and their properties",
            "Types of organic reactions (substitution, addition, elimination, oxidation-reduction)",
            "Isomers (structural, geometric, optical)",
            "Polymers and addition/condensation polymerization",
            "Amino acids, proteins, and peptide bonds",
            "Carbohydrates (monosaccharides, disaccharides, polysaccharides)",
            "Lipids and nucleic acid basics",
        ],
    },
}

DIFFICULTIES = {
    "local": (
        "Local/sectional exam level — questions test single concepts, straightforward "
        "calculations, and direct recall. Comparable to USNCO local exam (Part I) difficulty. "
        "Accessible to a well-prepared high school chemistry student."
    ),
    "national": (
        "National exam level — questions require multi-step reasoning, integration of two or "
        "more concepts, and deeper conceptual understanding. Comparable to USNCO national "
        "round difficulty. Challenging even for top competitors."
    ),
}

QUESTION_TYPES = {
    "mc": "Multiple Choice — 4 options (A–D), one best answer. USNCO local exam format.",
}
