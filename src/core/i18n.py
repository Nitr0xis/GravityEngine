# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# SPDX-License-Identifier: GPL-3.0-or-later

"""Small runtime translation catalog for the simulator interface."""

import re

_FR = {
    "N-BODY GRAVITY SIMULATOR": "SIMULATEUR GRAVITATIONNEL À N CORPS",
    "Explore the mechanics of the cosmos.": "Explorez la mécanique du cosmos.",
    "Simulation": "Simulation",
    "Target FPS": "FPS cible",
    "Time Acceleration": "Accélération du temps",
    "Physics Step (dt_sim)": "Pas de physique (dt_sim)",
    "Physics": "Physique",
    "Enable Reversed Gravity": "Activer la gravité répulsive",
    "Enable Random Speed Mode": "Vitesse aléatoire",
    "Bodies Density": "Densité des corps",
    "Enable Body Fusions": "Activer la fusion des corps",
    "Collision Model": "Modèle de collision",
    "Fusion": "Fusion",
    "Rebound": "Rebond",
    "Collision Restitution": "Restitution des collisions",
    "Accelerated CCD": "CCD accéléré",
    "Barnes-Hut Theta": "Thêta de Barnes-Hut",
    "Adaptive Timestep Eta": "Eta du pas adaptatif",
    "Block Timesteps": "Pas de temps par blocs",
    "Plummer Softening": "Adoucissement de Plummer",
    "Launch Velocity Scale": "Échelle de vitesse au lancement",
    "Use exact launch velocity": "Saisie exacte de la vitesse",
    "Exact Vx (m/s)": "Vx exacte (m/s)",
    "Exact Vy (m/s)": "Vy exacte (m/s)",
    "Random-Generated Bodies Count": "Nombre de corps aléatoires",
    "Random Seed": "Graine aléatoire",
    "Visual": "Affichage",
    "Camera Zoom": "Zoom de la caméra",
    "Show Vectors": "Afficher les vecteurs",
    "Show Named Body Labels": "Afficher le nom des corps nommés",
    "Displays the names of named bodies above them.": "Affiche le nom des corps nommés au-dessus d'eux.",
    "Vector Scale": "Échelle des vecteurs",
    "Gravitational Lensing Grid": "Grille de lentille gravitationnelle",
    "Grid Lens Strength": "Intensité de la grille",
    "Grid Spacing (screen px)": "Espacement de la grille (px)",
    "Field Heatmap": "Carte thermique du champ",
    "Field map": "Carte du champ",
    "Strength": "Intensité",
    "Potential": "Potentiel",
    "Diagnostics Graph": "Graphique des diagnostics",
    "Trajectory Prediction": "Prédiction de trajectoire",
    "Kepler Orbit Overlay": "Orbite képlérienne",
    "Teacher Mode": "Mode enseignant",
    "UI": "Interface",
    "Screen mode": "Thème",
    "Light": "Clair",
    "Dark": "Sombre",
    "Body Selection": "Sélection d'un corps",
    "Body number": "Numéro du corps",
    "Select": "Sélectionner",
    "Classroom Scenarios": "Scénarios pédagogiques",
    "Clear Simulation": "Vider la simulation",
    "Save Scenario": "Enregistrer le scénario",
    "Open Scenario": "Ouvrir un scénario",
    "Measure (M)": "Mesure (M)",
    "Edit Selected Body": "Modifier le corps sélectionné",
    "Select a body to edit it.": "Sélectionnez un corps à modifier.",
    "Pause the simulation before editing.": "Mettez en pause avant toute modification.",
    "Fixed / anchored": "Fixe / ancré",
    "Name": "Nom",
    "Name : ": "Nom : ",
    "X (m)": "X (m)",
    "Y (m)": "Y (m)",
    "Vx (m/s)": "Vx (m/s)",
    "Vy (m/s)": "Vy (m/s)",
    "Mass (kg)": "Masse (kg)",
    "Radius (m)": "Rayon (m)",
    "Density (kg/m³)": "Densité (kg/m³)",
    "Color (#RRGGBB)": "Couleur (#RRGGBB)",
    "History": "Historique",
    "Undo": "Annuler",
    "Redo": "Rétablir",
    "Reset to Initial State": "Revenir à l'état initial",
    "Seek to simulation time (s)": "Aller au temps simulé (s)",
    "Advanced (Collisions)": "Avancé (collisions)",
    "Enable Adaptive Substeps": "Activer les sous-pas adaptatifs",
    "Substep Precision (+N extra)": "Précision des sous-pas (+N)",
    "Force Method Threshold (n)": "Seuil de la méthode des forces (n)",
    "Save": "Enregistrer",
    "Load": "Charger",
    "Export CSV": "Exporter CSV",
    "Close": "Fermer",
    "Configuration": "Configuration",
    "Language": "Langue",
    "French": "Français",
    "English": "Anglais",
    "Focus": "Suivre",
    "Selects the interface language.": "Choisit la langue de l'interface.",
    "Enter a number": "Saisir un nombre",
    "Enter text": "Saisir du texte",
    "Enter a body number, then press Enter or click Select.": "Saisissez un numéro puis appuyez sur Entrée ou Sélectionner.",
    "Selects the body with the entered number.": "Sélectionne le corps portant ce numéro.",
    "Sets the target frame rate for the simulation.": "Définit la fréquence d'affichage cible.",
    "Playback speed (simulated seconds per real second). Does not change the physics step size.": "Vitesse de lecture (secondes simulées par seconde réelle). Ne change pas le pas physique.",
    "Simulated seconds advanced by each physics step. Smaller is more accurate.": "Secondes simulées par pas physique. Un pas plus petit est plus précis.",
    "Reverses gravitational attraction into repulsion.": "Inverse l'attraction gravitationnelle en répulsion.",
    "Gives newly created bodies a random velocity.": "Attribue une vitesse aléatoire aux nouveaux corps.",
    "Sets the density of newly created bodies.": "Définit la densité des nouveaux corps.",
    "Allows bodies to absorb smaller bodies on collision.": "Autorise les corps à absorber les plus petits lors d'une collision.",
    "Fuse colliding bodies or resolve them elastically.": "Fusionne les corps ou résout le choc par rebond.",
    "Normal restitution coefficient for rebound collisions.": "Coefficient de restitution normale des rebonds.",
    "Samples quadratic relative trajectories for close collision detection.": "Échantillonne les trajectoires relatives pour détecter les collisions proches.",
    "Adjusts the accuracy and speed of the Barnes-Hut calculation.": "Règle la précision et la vitesse du calcul Barnes-Hut.",
    "Safety factor for acceleration and close-encounter timestep estimates.": "Facteur de sécurité pour accélération et rencontres proches.",
    "Uses power-of-two timestep classes for hierarchical systems.": "Utilise des pas de temps en puissances de deux.",
    "Adds a Plummer softening length to avoid singular forces.": "Ajoute une longueur d'adoucissement pour éviter les forces singulières.",
    "Slingshot multiplier. At 1× the arrow is the distance travelled in one real second.": "Facteur de lancement. À 1×, la flèche représente le déplacement en une seconde réelle.",
    "Overrides drag aiming with the entered velocity for new bodies.": "Utilise cette vitesse pour les nouveaux corps au lieu du glisser.",
    "Exact component used when exact launch velocity is enabled.": "Composante appliquée si la vitesse exacte est activée.",
    "Sets the number of bodies created when generating an environment.": "Définit le nombre de corps d'un environnement aléatoire.",
    "Seed for reproducible random body generation.": "Graine pour reproduire les environnements aléatoires.",
    "Adjusts the camera zoom level.": "Règle le niveau de zoom.",
    "Displays each body's velocity and force vectors.": "Affiche les vecteurs vitesse et force.",
    "Adjusts the size of the displayed vectors.": "Règle la taille des vecteurs affichés.",
    "Displays a grid that visualizes gravitational lensing.": "Affiche une grille d'effet de lentille gravitationnelle.",
    "Adjusts the strength of the grid's deformation.": "Règle la déformation de la grille.",
    "Adjusts the grid spacing in screen pixels.": "Règle l'espacement de la grille en pixels.",
    "Shows a cached gravitational-strength heatmap (F3).": "Affiche une carte thermique du champ gravitationnel (F3).",
    "Chooses gravitational-field magnitude or gravitational potential.": "Choisit l'intensité du champ ou le potentiel gravitationnel.",
    "Shows kinetic, potential and total energy history (F2).": "Affiche l'historique des énergies cinétique, potentielle et totale (F2).",
    "Predicts the selected body's path in a static field (F4).": "Prévoit la trajectoire du corps sélectionné dans un champ fixe (F4).",
    "Overlays the selected body's osculating two-body ellipse (F5).": "Superpose l'ellipse képlérienne instantanée du corps (F5).",
    "Hides per-body information overlays.": "Masque les informations des corps.",
    "Chooses the light or dark interface theme.": "Choisit le thème clair ou sombre.",
    "Saves the current simulation as a JSON scenario.": "Enregistre la simulation dans un scénario JSON.",
    "Loads and validates a JSON scenario.": "Charge et valide un scénario JSON.",
    "Click three points to measure distance and angle.": "Cliquez trois points pour mesurer une distance et un angle.",
    "Edit physical properties while the simulation is paused.": "Modifie les propriétés physiques lorsque la simulation est en pause.",
    "Prevents the body from moving under gravity.": "Empêche le corps de bouger sous l'effet de la gravité.",
    "Restores the previous saved simulation state.": "Restaure l'état précédent de la simulation.",
    "Restores the next state after undo.": "Restaure l'état suivant après Annuler.",
    "Rewinds the bounded simulation history to its first state.": "Revient au premier état conservé dans l'historique.",
    "Enter a retained simulation time; pause before seeking.": "Saisissez un temps conservé dans l'historique; mettez en pause.",
    "Splits physics steps into substeps to better handle fast-moving bodies.": "Découpe les pas physiques pour mieux gérer les corps rapides.",
    "Sets the maximum number of additional adaptive substeps.": "Définit le nombre maximal de sous-pas adaptatifs supplémentaires.",
    "Sets the body count threshold for using the Barnes-Hut method.": "Définit le seuil de corps à partir duquel utiliser Barnes-Hut.",
    "Saves the current settings to the configuration file.": "Enregistre les paramètres actuels.",
    "Loads the most recently saved settings.": "Charge les derniers paramètres enregistrés.",
    "Exports current body positions and physical properties to CSV.": "Exporte les positions et propriétés actuelles en CSV.",
    "Closes the configuration panel.": "Ferme le panneau de configuration.",
    "Heaviest body : None": "Corps le plus massif : aucun",
    "Oldest body : None": "Corps le plus ancien : aucun",
    "Nearest body : None": "Corps le plus proche : aucun",
    "Delete : Delete key": "Supprimer : touche Delete",
    "Hold H or I to display the help box": "Maintenez H ou I pour afficher l'aide",
    "Press C to show the config menu": "Appuyez sur C pour ouvrir la configuration",
    "Pause : Enabled": "Pause : activée",
    "Pause : Disabled": "Pause : désactivée",
    "GRAVITY ENGINE - CONTROLS GUIDE": "GRAVITY ENGINE - GUIDE DES COMMANDES",
    "MOUSE CONTROLS": "COMMANDES DE LA SOURIS",
    "KEYBOARD CONTROLS": "COMMANDES DU CLAVIER",
    "Left Click": "Clic gauche",
    "Left Click / Create body": "Clic gauche / créer un corps",
    "Select body / Create body (on empty space)": "Sélectionner / créer un corps (espace vide)",
    "Left Hold / Drag": "Maintenir / glisser",
    "Size a new body and aim its initial velocity": "Agrandir un corps et viser sa vitesse initiale",
    "Right Click + Drag": "Clic droit + glisser",
    "Pan camera view": "Déplacer la caméra",
    "Mouse Wheel ↑": "Molette ↑",
    "Zoom in (centered on cursor)": "Zoom avant (centré sur le curseur)",
    "Mouse Wheel ↓": "Molette ↓",
    "Zoom out (centered on cursor)": "Zoom arrière (centré sur le curseur)",
    "Reset camera to default position and zoom": "Réinitialiser la caméra",
    "Zoom in (screen-centered)": "Zoom avant (centré écran)",
    "Zoom out (screen-centered)": "Zoom arrière (centré écran)",
    "Pan camera with arrow keys": "Déplacer la caméra avec les flèches",
    "Pause / Unpause simulation": "Mettre en pause / reprendre",
    "Toggle focus on a selected body": "Suivre le corps sélectionné",
    "Toggle vectors display (red: velocity vectors, blue: force vectors)": "Afficher les vecteurs (vitesse et force)",
    "Toggle gravitational lensing grid (infinite background)": "Afficher la grille gravitationnelle",
    "Toggle random velocity mode (mass-proportional)": "Activer les vitesses aléatoires",
    "Toggle reversed gravity (repulsion)": "Inverser la gravité (répulsion)",
    "Take a screenshot": "Prendre une capture d'écran",
    "Export body state to timestamped CSV": "Exporter les corps en CSV horodaté",
    "Toggle distance and angle measurement": "Mesurer une distance et un angle",
    "Advance or dismiss the first-run tutorial": "Avancer ou fermer le tutoriel",
    "Toggle energy diagnostics graph": "Afficher le graphique d'énergie",
    "Toggle gravitational-field heatmap": "Afficher la carte thermique gravitationnelle",
    "Toggle trajectory prediction / Kepler ellipse": "Afficher la prédiction / ellipse de Kepler",
    "Undo / redo a saved simulation state": "Annuler / rétablir un état simulé",
    "Rewind / advance one step while paused": "Reculer / avancer d'un pas en pause",
    "Reset to the oldest retained simulation state": "Revenir au premier état conservé",
    "Delete selected body": "Supprimer le corps sélectionné",
    "Toggle this help overlay": "Afficher / masquer cette aide",
    "Toggle the config panel": "Afficher / masquer la configuration",
    "Exit program": "Quitter le programme",
    "Release H or I to close": "Relâchez H ou I pour fermer",
    "Osculating two-body Kepler ellipse": "Ellipse de Kepler osculatrice à deux corps",
    "Osculating orbit around": "Orbite osculatrice autour de",
    "Energy: K red / U blue / E green": "Énergie : K rouge / U bleu / E vert",
    "Tutorial 1/3: click empty space to create a body.  F1: next": "Tutoriel 1/3 : cliquez dans le vide pour créer un corps. F1 : suite",
    "Tutorial 2/3: drag from the body to set its initial velocity.  F1: next": "Tutoriel 2/3 : glissez depuis le corps pour définir sa vitesse. F1 : suite",
    "Tutorial 3/3: select a body to inspect its orbit and energy.  F1: next": "Tutoriel 3/3 : sélectionnez un corps pour voir son orbite et son énergie. F1 : suite",
    "Load Scenario": "Charger le scénario",
    "Free fall": "Chute libre",
    "Two-body problem": "Problème à deux corps",
    "Orbit and escape": "Orbite et libération",
    "Kepler's laws": "Lois de Kepler",
    "Vis-viva equation": "Équation vis-viva",
    "Hohmann transfer": "Transfert de Hohmann",
    "Gravity assist": "Assistance gravitationnelle",
    "Lagrange points": "Points de Lagrange",
    "Hill sphere": "Sphère de Hill",
    "Three-body problem": "Problème à trois corps",
    "Three bodies": "Trois corps",
    "Binary star and exoplanet": "Binaire et exoplanète",
    "Simplified solar system": "Système solaire simplifié",
    "Complete solar system": "Système solaire complet",
    "Tidal force": "Force de marée",
    "Repulsive gravity": "Gravité répulsive",
    "Celestial body": "Astre",
    "Probe": "Sonde",
    "Body A": "Corps A",
    "Body B": "Corps B",
    "Body C": "Corps C",
    "Star": "Étoile",
    "Planet": "Planète",
    "Inner planet": "Planète interne",
    "Outer planet": "Planète externe",
    "Circular-orbit probe": "Sonde circulaire",
    "Escape-velocity probe": "Sonde de libération",
    "Central body": "Astre central",
    "Primary mass": "Masse primaire",
    "Secondary mass": "Masse secondaire",
    "L4 probe": "Sonde L4",
    "Test moon": "Lune test",
    "Companion": "Compagnon",
    "Sun": "Soleil",
    "Earth": "Terre",
    "Moon": "Lune",
    "Mercury": "Mercure",
    "Venus": "Vénus",
    "Jupiter": "Jupiter",
    "Saturn": "Saturne",
    "Uranus": "Uranus",
    "Neptune": "Neptune",
    "Phobos": "Phobos",
    "Deimos": "Deimos",
    "Io": "Io",
    "Europa": "Europe",
    "Ganymede": "Ganymède",
    "Callisto": "Callisto",
    "Amalthea": "Amalthée",
    "Mimas": "Mimas",
    "Enceladus": "Encelade",
    "Tethys": "Téthys",
    "Dione": "Dioné",
    "Rhea": "Rhéa",
    "Titan": "Titan",
    "Hyperion": "Hypérion",
    "Iapetus": "Japet",
    "Phoebe": "Phœbé",
    "Miranda": "Miranda",
    "Ariel": "Ariel",
    "Umbriel": "Umbriel",
    "Titania": "Titania",
    "Oberon": "Obéron",
    "Triton": "Triton",
    "Proteus": "Protée",
    "Nereid": "Néréide",
    "Charon": "Charon",
    "Styx": "Styx",
    "Nix": "Nix",
    "Kerberos": "Kerbéros",
    "Hydra": "Hydra",
    "Hi'iaka": "Hiʻiaka",
    "Namaka": "Namaka",
    "Dysnomia": "Dysnomie",
    "MK2": "MK2",
    "Ceres": "Cérès",
    "Pluto": "Pluton",
    "Haumea": "Hauméa",
    "Makemake": "Makémaké",
    "Eris": "Éris",
    "Vesta": "Vesta",
    "Pallas": "Pallas",
    "Hygiea": "Hygie",
    "Eros": "Éros",
    "Psyche": "Psyché",
    "Davida": "Davida",
    "Interamnia": "Interamnia",
    "Test point A": "Point A",
    "Test point B": "Point B",
    "Mass A": "Masse A",
    "Mass B": "Masse B",
    "Load preset": "Charger un préréglage",
    "Create a body": "Créer un corps",
    "A table or chart": "Un lycée / une classe préparatoire",
    "Body count": "Nombre de corps",
    "Loaded classroom scenario": "Scénario pédagogique chargé",
    "High school": "Lycée",
    "Preparatory class": "Prépa",
    "Click a scenario to load it:": "Cliquez sur un scénario pour le charger :",
    "Cancel": "Abandonner",
    "Helpful Boxes Edition": "Édition avec bulles d'aide",
    "Config saved": "Configuration enregistrée",
    "Configuration loaded": "Configuration chargée",
    "CSV exported": "CSV exporté",
    "CSV export failed": "Échec de l'export CSV",
    "Camera reset": "Caméra réinitialisée",
    "Camera focus disabled": "Suivi de caméra désactivé",
    "No body is selected": "Aucun corps n'est sélectionné",
}

_PREFIX_FR = {
    "Name : ": "Nom : ",
    "Heaviest body : ": "Corps le plus massif : ",
    "Oldest body : ": "Corps le plus ancien : ",
    "Number of bodies : ": "Nombre de corps : ",
    "Total mass : ": "Masse totale : ",
    "Simulation age : ": "Âge de la simulation : ",
    "Camera zoom : ": "Zoom caméra : ",
    "FPS : ": "FPS : ",
    "Age : ": "Âge : ",
    "Mass : ": "Masse : ",
    "Radius : ": "Rayon : ",
    "Volume : ": "Volume : ",
    "Density : ": "Densité : ",
    "Kinetic energy : ": "Énergie cinétique : ",
    "Force applied : ": "Force appliquée : ",
    "Velocity : ": "Vitesse : ",
    "Coordinates : ": "Coordonnées : ",
    "Orbit : ": "Orbite : ",
    "Nearest body : ": "Corps le plus proche : ",
    "Body number ": "Numéro de corps ",
    "Body n°": "Corps n°",
    "Scenario saved: ": "Scénario enregistré : ",
    "Scenario loaded: ": "Scénario chargé : ",
    "Loaded classroom scenario: ": "Scénario pédagogique chargé : ",
    "Camera focus enabled on body ": "Suivi de caméra activé sur le corps ",
    "Capture failed: ": "Échec de la capture : ",
    "Pause : ": "Pause : ",
    "1 s = ": "1 s = ",
}

_EN = {
    french: english
    for english, french in _FR.items()
    if english != french
}
_EN.update({
    "Mesurer g à proximité d'un astre.": "Measure g near a celestial body.",
    "Observer le barycentre et la masse réduite.": "Observe the barycenter and reduced mass.",
    "Comparer vitesse circulaire et vitesse de libération.": "Compare circular and escape velocities.",
    "Comparer périodes et demi-grands axes.": "Compare orbital periods and semi-major axes.",
    "Tester la vitesse à différents points de l'orbite.": "Test velocity at different points in an orbit.",
    "Injecter une sonde vers une orbite de 12 000 km.": "Inject a probe into a 12,000 km orbit.",
    "Trajectoire simplifiée de type Voyager 1 : départ de la sphère d'influence terrestre avec une impulsion initiale, puis survol non frontal de Jupiter.": "Simplified Voyager 1-like trajectory: departure from Earth's sphere of influence with an initial impulse, followed by a non-head-on Jupiter flyby.",
    "Transfert Terre-Jupiter simplifié; la vitesse initiale représente la propulsion de départ et son orientation est réglée pour une assistance gravitationnelle sans demi-tour brutal.": "Simplified Earth-to-Jupiter transfer; initial velocity represents powered departure and its direction is tuned for a gravity assist without an abrupt reversal.",
    "Explorer les équilibres du problème restreint.": "Explore equilibria in the restricted three-body problem.",
    "Étudier l'influence gravitationnelle d'un satellite.": "Study a satellite's gravitational influence.",
    "Comparer trajectoires proches et sensibilité initiale.": "Compare nearby trajectories and sensitivity to initial conditions.",
    "Observer le mouvement d'une étoile autour du barycentre.": "Observe a star's motion around the barycenter.",
    "Explorer des orbites planétaires à échelle réelle.": "Explore planetary orbits at real scale.",
    "Comparer le champ gravitationnel en deux points voisins.": "Compare the gravitational field at two nearby points.",
    "Comparer attraction newtonienne et répulsion.": "Compare Newtonian attraction and repulsion.",
    "g = GM/R²": "g = GM/R²",
    "μ = m₁m₂/(m₁+m₂)": "μ = m₁m₂/(m₁+m₂)",
    "v_c = √(GM/r), v_e = √(2GM/r)": "v_c = √(GM/r), v_e = √(2GM/r)",
    "T² ∝ a³": "T² ∝ a³",
    "v² = GM(2/r − 1/a)": "v² = GM(2/r − 1/a)",
    "Δv et durée de transfert de Hohmann": "Δv and Hohmann transfer duration",
    "Conservation de l'énergie dans le référentiel planétaire": "Energy conservation in the planet's reference frame",
    "Échange d'énergie orbitale avec une planète mobile": "Orbital energy exchange with a moving planet",
    "L₄/L₅ stables si μ₂/μ₁ < 0,03852": "L₄/L₅ stable if μ₂/μ₁ < 0.03852",
    "Problème des trois corps et chaos": "Three-body problem and chaos",
    "Conservation du barycentre dans un système binaire": "Barycenter conservation in a binary system",
    "Kepler et gravitation universelle": "Kepler's laws and universal gravitation",
    "F = ±GMm/r²": "F = ±GMm/r²",
    "Grille gravitationnelle activée": "Gravitational grid enabled",
    "Grille gravitationnelle désactivée": "Gravitational grid disabled",
    "Explorer le Soleil et les huit planètes sur leurs orbites autour du Soleil.": "Explore the Sun and eight planets in their orbits around the Sun.",
    "Explorer le Soleil, les planètes, leurs lunes, des astéroïdes et dix comètes connues.": "Explore the Sun, planets, their moons, asteroids, and ten known comets.",
    "Gravitation newtonienne et lois de Kepler": "Newtonian gravitation and Kepler's laws",
    "Astre": "Celestial body",
    "Sonde": "Probe",
    "Corps A": "Body A",
    "Corps B": "Body B",
    "Corps C": "Body C",
    "Étoile": "Star",
    "Planète": "Planet",
    "Planète interne": "Inner planet",
    "Planète externe": "Outer planet",
    "Sonde circulaire": "Circular-orbit probe",
    "Sonde de libération": "Escape-velocity probe",
    "Astre central": "Central body",
    "Masse primaire": "Primary mass",
    "Masse secondaire": "Secondary mass",
    "Sonde L4": "L4 probe",
    "Lune test": "Test moon",
    "Compagnon": "Companion",
    "Soleil": "Sun",
    "Terre": "Earth",
    "Point A": "Test point A",
    "Point B": "Test point B",
    "Masse A": "Mass A",
    "Masse B": "Mass B",
})


def translate(text, language=None):
    """Translate a UI string using the engine's active language."""
    if not isinstance(text, str):
        return text
    from core import state
    engine = state.engine
    language = language or getattr(engine, "language", "en")
    if language != "fr":
        if text in _EN:
            return _EN[text]
        match = re.fullmatch(r"(?:Le )?corps n°(\d+) n'existe pas\.?", text, re.IGNORECASE)
        if match:
            return f"Body n°{match.group(1)} does not exist"
        for source, target in _PREFIX_FR.items():
            if text.startswith(target):
                text = source + text[len(target):]
                break
        text = text.replace(" années terrestres", " Earth years")
        text = text.replace(" année terrestre", " Earth year")
        text = text.replace(" masses terrestres)", " EM)")
        for orbit_class, translated_class in (
            ("elliptic", "elliptique"),
            ("hyperbolic", "hyperbolique"),
            ("parabolic", "parabolique"),
            ("undefined", "indéfinie"),
        ):
            text = text.replace(f"({translated_class})", f"({orbit_class})")
        match = re.fullmatch(r"Corps n°(\d+) n'existe pas\.?", text)
        if match:
            return f"Body n°{match.group(1)} does not exist"
        match = re.fullmatch(r"(\d+) corps générés \(zoom : (.+)\)", text)
        if match:
            return f"Generated {match.group(1)} bodies (zoom: {match.group(2)})"
        match = re.fullmatch(r"Fiabilité numérique : (.+)", text)
        if match:
            return "Numerical reliability: " + match.group(1)
        match = re.fullmatch(r"Écart à la courbe de Kepler : (.+)", text)
        if match:
            return "Kepler curve distance: " + match.group(1)
        match = re.fullmatch(r"Suivi de caméra activé sur le corps (\d+)", text)
        if match:
            return "Camera focus enabled on body " + match.group(1)
        match = re.fullmatch(r"(\d+(?:\.\d+)?) corps", text)
        if match:
            return match.group(1) + " bodies"
        match = re.fullmatch(r"\+(\d+(?:\.\d+)?) pas", text)
        if match:
            return "+" + match.group(1) + " steps"
        return text
    if text in _FR:
        return _FR[text]
    text = text.replace(" Earth years", " années terrestres")
    text = text.replace(" Earth year", " année terrestre")
    text = text.replace(" EM)", " masses terrestres)")
    for orbit_class, translated_class in (
        ("elliptic", "elliptique"),
        ("hyperbolic", "hyperbolique"),
        ("parabolic", "parabolique"),
        ("undefined", "indéfinie"),
    ):
        text = text.replace(f"({orbit_class})", f"({translated_class})")
    match = re.fullmatch(r"Body n°(\d+) does not exist", text)
    if match:
        return f"Le corps n°{match.group(1)} n'existe pas"
    for source, target in _PREFIX_FR.items():
        if text.startswith(source):
            return target + text[len(source):]
    match = re.fullmatch(r"Load next: (.+)", text)
    if match:
        return "Charger : " + _FR.get(match.group(1), match.group(1))
    match = re.fullmatch(r"Load Scenario: (.+)", text)
    if match:
        return "Charger : " + _FR.get(match.group(1), match.group(1))
    match = re.fullmatch(r"Body number (\d+) does not exist\.", text)
    if match:
        return f"Le corps numéro {match.group(1)} n'existe pas."
    match = re.fullmatch(r"Numerical reliability: (.+)", text)
    if match:
        return "Fiabilité numérique : " + match.group(1)
    match = re.fullmatch(r"Kepler curve distance: (.+)", text)
    if match:
        return "Écart à la courbe de Kepler : " + match.group(1)
    match = re.fullmatch(r"Generated (\d+) bodies \(zoom: (.+)\)", text)
    if match:
        return f"{match.group(1)} corps générés (zoom : {match.group(2)})"
    match = re.fullmatch(r"(\d+(?:\.\d+)?) bodies", text)
    if match:
        return f"{match.group(1)} corps"
    match = re.fullmatch(r"\+(\d+(?:\.\d+)?) steps", text)
    if match:
        return f"+{match.group(1)} pas"
    match = re.fullmatch(r"Config v(.+) loaded \(engine v(.+)\)", text)
    if match:
        return f"Configuration v{match.group(1)} chargée (moteur v{match.group(2)})"
    match = re.fullmatch(
        r"Warning: (\d+) properties not applied \(version mismatch\?\)", text
    )
    if match:
        return f"Attention : {match.group(1)} propriétés ignorées (versions incompatibles ?)"
    if text.startswith("Config load failed: "):
        return "Échec du chargement : " + text[len("Config load failed: "):]
    return text


def set_language(engine, language):
    if language not in ("en", "fr"):
        raise ValueError(f"Unsupported language: {language}")
    engine.language = language
