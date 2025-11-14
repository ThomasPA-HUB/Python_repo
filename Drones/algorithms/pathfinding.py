CELL_SIZE = 13

import heapq
import math

class Pathfinding:
    
    def __init__(self, app):
        self.app = app
        
    #Tips : Dijkstra visite tout alors que A* => Heuristique Euclidienne
    # --------------------------------------------------------
    # A* Pathfinding
    # Combine Djikstra et BFS => dernier algo : Opti et efficace. 
    # --------------------------------------------------------
    def heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])  #Estimation de la distante restante ( distance Manhattan)
     #Exemple concret : (0,0) => (3, 4)
     # h = abs(3-0) + (4-0) = 7 

     #https://github.com/ademakdogan/Implementation-of-A-Algorithm-Visualization-via-Pyp5js-/blob/master/AStar.py
    def find_path_astar(self, start, goal):
        open_set = []
        heapq.heappush(open_set, (0, start))
        parents, distance_remain = {}, {start: 0}
        estimated_total_distance = {start: self.heuristic(start, goal)}
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1),
                      (1, 1), (1, -1), (-1, 1), (-1, -1)]
        visited = set() #flag pour eviter de traiter 2x le même point
        
        while open_set:
            _, current = heapq.heappop(open_set)
            if current in visited:  # si deja visité, on passe
                continue     
            visited.add(current)
            
            
            # Colorier la case visitée
            #cx, cy = current
            #self.canvas.create_rectangle(
             #   cx * CELL_SIZE, cy * CELL_SIZE,
             #   (cx + 1) * CELL_SIZE, (cy + 1) * CELL_SIZE,
             #   fill="#a3d2ff", outline="", tags="visited"
            #)
            #self.canvas.update_idletasks()
            #self.root.update()
            #time.sleep(0.1)  # vitesse de visualisation
    
            if current == goal:   #si on atteint l'objectif Drapeau 
                path = []
                while current in parents: # Alors on construit le chemin de goal => start via list des parents
                    path.append(current)
                    current = parents[current]
                path.append(start)
                path.reverse()
                
               # # colorier le chemin final
               # for (px, py) in path:
               #     self.canvas.create_rectangle(
               #         px * CELL_SIZE, py * CELL_SIZE,
               #         (px + 1) * CELL_SIZE, (py + 1) * CELL_SIZE,
               #         fill="#ffb347", outline="", tags="path"
               #)
               # self.canvas.update()
                return path
            
            
            x, y = current
            for dx, dy in directions:   # Partie exploration des voisins 
                nx, ny = x + dx, y + dy # On Calcule les coord de nx, ny
                if not (0 <= nx < self.app.width and 0 <= ny < self.app.height):  # On vérifie que l'on soit bien dans la grille 
                    continue
                if self.app.grid[ny][nx] == 1: # Pas de murs devant nous "==0"
                    continue
                neighbor = (nx, ny)
                dist_total_start_to_neighbor = distance_remain[current] + (math.sqrt(2) if dx and dy else 1) # si deplacement diagonal => on ajoute sqrt(2) sinon 1 
                if dist_total_start_to_neighbor < distance_remain.get(neighbor, float("inf")): # si le chemin est plus court 
                    parents[neighbor] = current
                    distance_remain[neighbor] = dist_total_start_to_neighbor
                    estimated_total_distance[neighbor] = dist_total_start_to_neighbor + self.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (estimated_total_distance[neighbor], neighbor))
        return []
    
    # --------------------------------------------------------
    # Dijkstra
    # Cet algorithme explore tous les chemins les plus courts possible depuis le départ,
    # Avantage => il se trompe rarement. Inconvénients => très gourmand en temps et ressources
    # --------------------------------------------------------
    # https://major-prepa.com/python/algorithme-dijkstra/
    def find_path_dijkstra(self, start, goal):
        width, height = self.app.width, self.app.height
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1),
                      (1, 1), (1, -1), (-1, 1), (-1, -1)]
        distance = {start: 0}
        parent = {}  # permet de construire le chemin
        heap = [(0, start)]  # 
        sommets_visited = set() #flag pour les nodes déjà visités 
        while heap:
            dist, current = heapq.heappop(heap)
            if current in sommets_visited: #  on ajoute sommets visité => on ignore
                continue
            sommets_visited.add(current)
            if current == goal: # si destination atteinte => on break la recherche 
                break
            for dx, dy in directions:  # on visite les voisins 
                nx, ny = current[0] + dx, current[1] + dy
                if 0 <= nx < width and 0 <= ny < height and self.app.grid[ny][nx] == 0:  # on checke que le node vosin est dans la grille et que pas d'obstacle "==1""
                    new_dist = dist + 1 # prends en compte les chemins déjà parcouru
                    if new_dist < distance.get((nx, ny), float("inf")): #Si le sommet n’est pas visité et que la distance à ce sommet est plus petite que la distance minimale, strictement
                        distance[(nx, ny)] = new_dist #MAJ de la distance 
                        parent[(nx, ny)] = current  # on garde le parent pour construire le chemin
                        heapq.heappush(heap, (new_dist, (nx, ny))) #ajout du voisin la heap pour être exploré plus tard 
        path = []
        node = goal
        while node in parent:
            path.append(node)
            node = parent[node]
        if node == start:  #si on atteint le chemin trouvé , 
            path.append(start)
            path.reverse()
            return path
        # if not connected, return empty
        return []
     
    # --------------------------------------------------------
    # Greedy Best-First Search
    # Cet algorithme utlise l'heuristic Manahtan pour trouver la direction la plus proche du drapeau. 
    # Avantage => il va vite et peu de ressource. Inconvénients => il peut se tromper
    # --------------------------------------------------------
    def find_path_greedy(self, start, goal):
        open_set = []
        heapq.heappush(open_set, (self.heuristic(start, goal), start))
        came_from = {}
        visited = set()
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1),
                      (1, 1), (1, -1), (-1, 1), (-1, -1)]
    
        while open_set:
            _, current = heapq.heappop(open_set)
            if current in visited:
                continue
            visited.add(current)
    
            # Si on atteint la cible
            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.append(start)
                path.reverse()
                return path
    
            x, y = current
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < self.app.width and 0 <= ny < self.app.height):
                    continue
                if self.app.grid[ny][nx] == 1:
                    continue
                neighbor = (nx, ny)
                if neighbor not in visited:  
                    came_from[neighbor] = current
                    # Seule la distance estimée à la cible est prise en compte
                    priority = self.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (priority, neighbor))
    
        return []