"""Perillas de equilibrio del combate: todos los números del jugador y de las reglas, en un sitio.

Los números de cada enemigo (vida, ataque, daño, defensa) viven en `stories/*.yaml`.
"""

PLAYER_DAMAGE = 3  # Daño fijo del arma del jugador (diseño: daño fijo, sin tirada de daño).
PLAYER_ARMOR = 0  # El jugador no lleva armadura: el enemigo acierta con d20 + ataque >= 10.
ENEMY_HIT_BASE = 10  # Dificultad base para que un enemigo acierte; se le suma la armadura.
DEFAULT_ENEMY_DEFENSE = 10  # Dificultad de acertar al enemigo si la historia no dice otra.
FLEE_DIFFICULTY = 12  # Huir: d20 + suerte >= 12 (diseño).
DROP_CHANCE = 0.08  # Caída de portadora: probabilidad al inicio de cada ronda (diseño: 8 %).
