
from enum import Enum

# Énumération pour l'état du nœud
class NodeState(Enum):
    OPEN = 1
    CLOSED = 0

# Classe simplifiée pour représenter un Nœud du RCG
class Node:
    def __init__(self, node_id, state=NodeState.OPEN, is_end_node=False):
        self.id = node_id
        self.state = state
        self.is_end_node = is_end_node
        # Position, lap_id, et autres données RCG...

    def is_open(self):
        return self.state == NodeState.OPEN

# Classe pour simuler le RCG et ses opérations
class RCG:
    def __init__(self):
        self.nodes = {}  # Stocke les nœuds par ID
        # self.adj = {}    # Liste d'adjacence pour le graphe

    # Fonctions de simulation du RCG (nécessaires pour l'algorithme)
    def get_neighbor(self, node, direction):
        # Simulation: Retourne un voisin pour la direction donnée ('L', 'U', 'D', 'R')
        # En réalité, cette fonction lirait la structure d'adjacence du RCG.
        # Retourne un nœud ou None
        return None

    def is_adjacent_to_unknown(self, node):
        # Simulation: Vérifie si le nœud touche la zone inconnue
        return False

# Type de retour pour la trajectoire
TSPTrajectory = list[int]