import time
import math
from collections import deque
import heapq

CELL_SIZE = 13

    
class Exploration:
    
    def __init__(self, app):
        self.app = app

        self.map_manager = app.map_manager
        self.drone_manager = app.drone_manager
        self.local_planner = LocalPlanner(self.map_manager, self.drone_manager)

    # --------------------------------------------------------
    # Drone
    # Exploration basique with mini raytracing to detect flag  
    # -------------------------------------------------------- 
    def explore_classic(self, start):
       """Explore la carte avec une zone de détection circulaire fluide autour du drone."""
       
   
       t_global_start = time.perf_counter()
       t_calc_start = time.perf_counter()
       
       x, y = start
       visited = set([start])
   
       # Directions : droite, bas, gauche, haut (sens horaire)
       directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
       direction_index = 0  # commence vers la droite
   
       drone = self.app.drones[self.app.selected_drone_index]
       drone_id = drone["drone_id"]
   
       exploration_speed = 0.1
       detection_radius = 6  # rayon du cercle
   
       def can_move(nx, ny):
           return 0 <= nx < self.app.width and 0 <= ny < self.app.height and self.app.grid[ny][nx] == 0
   
       def Verif_ligne_of_sight(x1, y1, x2, y2):
           dx = x2 - x1
           dy = y2 - y1
           steps = max(abs(dx), abs(dy))
           if steps == 0:
               return True
           x_inc = dx / steps
           y_inc = dy / steps
           cx, cy = x1 + 0.5, y1 + 0.5
           for _ in range(steps):
               cx += x_inc
               cy += y_inc
               gx, gy = int(cx), int(cy)
               if 0 <= gx < self.app.width and 0 <= gy < self.app.height:
                   if self.app.grid[gy][gx] == 1:
                       return False
           return True
   
       def flag_in_range(x, y, radius=2):
           fx, fy = self.app.flag_x, self.app.flag_y
           if abs(fx - x) <= radius and abs(fy - y) <= radius:
               return Verif_ligne_of_sight(x, y, fx, fy)
           return False
   
       # === Création initiale du cercle de détection ===
       cx = x * CELL_SIZE + CELL_SIZE / 2
       cy = y * CELL_SIZE + CELL_SIZE / 2
       radius_px = detection_radius * CELL_SIZE
   
       detection_circle = self.app.canvas.create_oval(
           cx - radius_px, cy - radius_px,
           cx + radius_px, cy + radius_px,
           outline="#ff0000",
           width=3,
           tags="detection_zone"
       )
   
       # Fonction pour mettre à jour la position du cercle
       def update_detection_circle(x, y):
           cx = x * CELL_SIZE + CELL_SIZE / 2
           cy = y * CELL_SIZE + CELL_SIZE / 2
           self.app.canvas.coords(
               detection_circle,
               cx - radius_px, cy - radius_px,
               cx + radius_px, cy + radius_px
           )
           
        # --- Préparation terminée (fin chrono "calc") ---
       t_calc_end = time.perf_counter()
       calc_time = t_calc_end - t_calc_start
    
        # --- Variables pour mesurer uniquement le temps animé/mouvement ---
       movement_time = 0.0    
   
       # --- Boucle principale ---
       for _ in range(self.app.width * self.app.height * 10):
           visited.add((x, y))
   
           # === Met à jour la position du cercle ===
           update_detection_circle(x, y)
   
           # === Vérifie la présence du drapeau ===
           flag_nearby = flag_in_range(x, y, detection_radius)
   
           # === Marque les cases visibles autour ===
           for dy in range(-detection_radius, detection_radius + 1):
               for dx in range(-detection_radius, detection_radius + 1):
                   nx, ny = x + dx, y + dy
                   if 0 <= nx < self.app.width and 0 <= ny < self.app.height:
                       dist = math.sqrt(dx**2 + dy**2)
                       if dist <= detection_radius and self.app.grid[ny][nx] == 0:
                           if Verif_ligne_of_sight(x, y, nx, ny):
                               if (nx, ny) not in visited:
                                   visited.add((nx, ny))
                                   self.app.canvas.create_rectangle(
                                       nx * CELL_SIZE, ny * CELL_SIZE,
                                       (nx + 1) * CELL_SIZE, (ny + 1) * CELL_SIZE,
                                       fill="#cceeff", outline="", tags="visited"
                                   )
                                   
   
           if flag_nearby:
               drone["has_flag"] = True
               break
   
           # === Déplace le drone ===
           drone["x"], drone["y"] = x, y
           self.app.canvas.coords(drone_id, x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2)
           self.app.canvas.tag_raise(drone_id)
           self.app.canvas.update_idletasks()
           self.app.root.update()
           
           
           t0 = time.perf_counter()
           time.sleep(exploration_speed)
           movement_time += (time.perf_counter() - t0)
   
           # === Mouvement logique (spirale) ===
           moved = False
           for i in [1, 0, -1, 2]:
               next_dir_index = (direction_index + i) % 4
               dx, dy = directions[next_dir_index]
               nx, ny = x + dx, y + dy
               if can_move(nx, ny) and (nx, ny) not in visited:
                   direction_index = next_dir_index
                   x, y = nx, ny
                   moved = True
                   break
   
           # Si on ne trouve pas de mouvement simple, cherche un chemin court
           if not moved:
               path = deque([(x, y, [])])
               seen = set([(x, y)])
               found_path = None
               while path:
                   cx, cy, p = path.popleft()
                   if (cx, cy) not in visited and self.app.grid[cy][cx] == 0:
                       found_path = p + [(cx, cy)]
                       break
                   for dx, dy in directions:
                       nx, ny = cx + dx, cy + dy
                       if 0 <= nx < self.app.width and 0 <= ny < self.app.height and (nx, ny) not in seen and self.app.grid[ny][nx] == 0:
                           seen.add((nx, ny))
                           path.append((nx, ny, p + [(nx, ny)]))
               if found_path:
                   for (nx, ny) in found_path:
                       x, y = nx, ny
                       visited.add((x, y))
                       # petit cercle de detection & coordonnee 
                       update_detection_circle(x, y)
                       if self.app.selection_circle and drone == self.app.drones[self.app.selected_drone_index]:
                           self.app.canvas.coords(
                               self.app.selection_circle,
                               x * CELL_SIZE + 4,
                               y * CELL_SIZE + 4,
                               (x + 1) * CELL_SIZE - 4,
                               (y + 1) * CELL_SIZE - 4
                       )
                       if drone == self.app.drones[self.app.selected_drone_index]:
                           self.app.update_coord_text()
                           
                       drone["x"], drone["y"] = x, y
                       self.app.canvas.coords(drone_id, x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2)
                       self.app.canvas.tag_raise(drone_id)
                       self.app.canvas.update_idletasks()
                       self.app.root.update()
                       t0 = time.perf_counter()
                       time.sleep(exploration_speed)
                       movement_time += (time.perf_counter() - t0)
               else:
                   break
   
       self.app.canvas.delete("detection_zone")
       t_global_end = time.perf_counter()
       total_time = t_global_end - t_global_start
       visited_count = len(visited)
       
       return visited_count, movement_time, calc_time, total_time
       
    # --------------------------------------------------------
    # Drone
    # Exploration Dichotomie + Astar  
    # -------------------------------------------------------- 
    def explore_dichotomic(self, start):
        """Exploration dichotomique : le drone divise la carte en zones et explore chacune récursivement.
        Déplacements réalistes case à case via flags voisins pour éviter de ré-explorer."""
        import heapq, math, time
    
        x, y = start
        visited = set()
        flagged = set()
        exploration_speed = 0.1
        detection_radius = 10
    
        drone = self.app.drones[self.app.selected_drone_index]
        drone_id = drone["drone_id"]
    
        calc_start = time.perf_counter()
        movement_time = 0.0
    
        def can_move(nx, ny):
            return 0 <= nx < self.app.width and 0 <= ny < self.app.height and self.app.grid[ny][nx] == 0
    
        def Verif_ligne_of_sight(x1, y1, x2, y2):
            dx, dy = x2 - x1, y2 - y1
            steps = max(abs(dx), abs(dy))
            if steps == 0:
                return True
            x_inc, y_inc = dx / steps, dy / steps
            cx, cy = x1 + 0.5, y1 + 0.5
            for _ in range(steps):
                cx += x_inc
                cy += y_inc
                gx, gy = int(cx), int(cy)
                if 0 <= gx < self.app.width and 0 <= gy < self.app.height and self.app.grid[gy][gx] == 1:
                    return False
            return True
    
        def flag_in_range(xp, yp, radius=2):
            fx, fy = self.app.flag_x, self.app.flag_y
            if abs(fx - xp) <= radius and abs(fy - yp) <= radius:
                return Verif_ligne_of_sight(xp, yp, fx, fy)
            return False
    
        # === Création du cercle de détection ===
        cx = x * CELL_SIZE + CELL_SIZE / 2
        cy = y * CELL_SIZE + CELL_SIZE / 2
        radius_px = detection_radius * CELL_SIZE
        detection_circle = self.app.canvas.create_oval(
            cx - radius_px, cy - radius_px,
            cx + radius_px, cy + radius_px,
            outline="#ff0000", width=3, tags="detection_zone"
        )
    
        def update_detection_circle(xp, yp):
            cx = xp * CELL_SIZE + CELL_SIZE / 2
            cy = yp * CELL_SIZE + CELL_SIZE / 2
            self.app.canvas.coords(
                detection_circle,
                cx - radius_px, cy - radius_px,
                cx + radius_px, cy + radius_px
            )
    
        def search(start, goal):
            sx, sy = start
            gx, gy = goal
            if not can_move(gx, gy):
                return None
            open_set = []
            #file de prio 
            heapq.heappush(open_set, (0 + abs(gx - sx) + abs(gy - sy), 0, (sx, sy), None))
            came_from = {}
            gscore = { (sx, sy): 0 }
            closed = set()
            while open_set:
                f, g, current, parent = heapq.heappop(open_set)
                if current in closed:
                    continue
                came_from[current] = parent
                #on remonte la chaine pour construire le chemin optimal 
                if current == (gx, gy):
                    path = []
                    cur = current
                    while cur is not None:
                        path.append(cur)
                        cur = came_from[cur]
                    path.reverse()
                    return path
                closed.add(current)
                cx, cy = current
                #on Explore haut, bas, gauche, droite
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx, ny = cx + dx, cy + dy
                    if not can_move(nx, ny) or (nx, ny) in closed:
                        continue
                    tentative_g = g + 1
                    #si on trouve un meilleur cout pour aller a (nx, ny), on l'ajout à la file avec son nouveau score
                    if tentative_g < gscore.get((nx, ny), 1e9):
                        gscore[(nx, ny)] = tentative_g
                        h = abs(gx - nx) + abs(gy - ny)
                        #renvoie la liste des coordonnées du chemin du point de départ de la cible
                        heapq.heappush(open_set, (tentative_g + h, tentative_g, (nx, ny), current))
            return None
    
        #on marque visité la case afin d'eviter de revisiter cette case   
        def mark_visited(px, py):
            visited.add((px, py))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = px + dx, py + dy
                    #on flag aussi les cases voisines libres afin de ne pas refaire la même zone inuilemet => ne se comporte pas otimalement
                    if 0 <= nx < self.app.width and 0 <= ny < self.app.height and self.app.grid[ny][nx] == 0:
                        flagged.add((nx, ny))
    
        def follow_path(path):
            nonlocal x, y, movement_time
            start_idx = 1 if path and path[0] == (x, y) else 0
            for (sx, sy) in path[start_idx:]:
                if not can_move(sx, sy):
                    return False
                x, y = sx, sy
                drone["x"], drone["y"] = x, y
                self.app.canvas.coords(drone_id, x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2)
                self.app.canvas.tag_raise(drone_id)
                update_detection_circle(x, y)
                
                #update petit cercle & coordonnee
                if self.app.selection_circle and drone == self.app.drones[self.app.selected_drone_index]:
                    self.app.canvas.coords(
                        self.app.selection_circle,
                        x * CELL_SIZE + 4,
                        y * CELL_SIZE + 4,
                        (x + 1) * CELL_SIZE - 4,
                        (y + 1) * CELL_SIZE - 4
                )
                if drone == self.app.drones[self.app.selected_drone_index]:
                    self.app.update_coord_text()
                            
                for dy in range(-detection_radius, detection_radius + 1):
                    for dx in range(-detection_radius, detection_radius + 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.app.width and 0 <= ny < self.app.height:
                            dist = math.sqrt(dx**2 + dy**2)
                            if dist <= detection_radius and self.app.grid[ny][nx] == 0:
                                if Verif_ligne_of_sight(x, y, nx, ny):
                                    if (nx, ny) not in visited:
                                        mark_visited(nx, ny)
                mark_visited(x, y)
                self.app.canvas.update_idletasks()
                self.app.root.update()
                t0 = time.perf_counter()
                time.sleep(exploration_speed)
                movement_time += time.perf_counter() - t0
                if flag_in_range(x, y, detection_radius):
                    return True
            return False
    
        #Dichotomie
        def explore_zone(x_min, x_max, y_min, y_max):
            nonlocal x, y
            x_min, x_max = max(0, x_min), min(self.app.width - 1, x_max)
            y_min, y_max = max(0, y_min), min(self.app.height - 1, y_max)
            if x_max - x_min <= 3 and y_max - y_min <= 3:
                while True:
                    #Si la zone est plus petite, on explore 
                    targets = []
                    for yy in range(y_min, y_max + 1):
                        for xx in range(x_min, x_max + 1):
                            #on cherche les cellules encore libres et non explorées
                            if can_move(xx, yy) and (xx, yy) not in visited and (xx, yy) not in flagged:
                                targets.append((xx, yy))
                    if not targets:
                        return False
                    #On trie les cibles par proximité du drone.
                    targets.sort(key=lambda t: abs(t[0] - x) + abs(t[1] - y))
                    reached_any = False
                    for tgt in targets:
                        path = search((x, y), tgt)
                        if path is None:
                            flagged.add(tgt)
                            continue
                        found = follow_path(path)
                        if found:
                            return True
                        reached_any = True
                        break
                    if not reached_any:
                        return False
            #On divise la zone en 4 sous quadrants => Nord-Ouest, NE, SO, SE
            xm = (x_min + x_max) // 2
            ym = (y_min + y_max) // 2
            quadrants = [
                (x_min, xm, y_min, ym),
                (xm + 1, x_max, y_min, ym),
                (x_min, xm, ym + 1, y_max),
                (xm + 1, x_max, ym + 1, y_max)
            ]
            quadrants = [q for q in quadrants if q[0] <= q[1] and q[2] <= q[3]]
            #on explore d'abord les quadrants les plus proches
            quadrants.sort(key=lambda q: abs(((q[0]+q[1])//2) - x) + abs(((q[2]+q[3])//2) - y))
            for qx0, qx1, qy0, qy1 in quadrants:
                cx = (qx0 + qx1) // 2
                cy = (qy0 + qy1) // 2
                found_target = None
                radius_search = max(qx1 - qx0, qy1 - qy0) + 1
                for r in range(radius_search):
                    for dy in range(-r, r+1):
                        for dx in range(-r, r+1):
                            tx, ty = cx + dx, cy + dy
                            if tx < qx0 or tx > qx1 or ty < qy0 or ty > qy1:
                                continue
                            if can_move(tx, ty) and (tx, ty) not in flagged:
                                path = search((x, y), (tx, ty))
                                if path is not None:
                                    found_target = (tx, ty, path)
                                    break
                        if found_target:
                            drone["has_flag"] = True
                            break
                    if found_target:
                        drone["has_flag"] = True
                        break
                if not found_target:
                    continue
                tx, ty, path = found_target
                if follow_path(path):
                    return True
                if explore_zone(qx0, qx1, qy0, qy1):
                    return True
            return False
    
        mark_visited(x, y)
        explore_zone(0, self.app.width - 1, 0, self.app.height - 1)
        calc_end = time.perf_counter()
        calc_time = calc_end - calc_start - movement_time
        visited_count = len(visited)
    
        self.app.canvas.delete("detection_zone")
        return visited_count, movement_time, calc_time
    
    
    # --------------------------------------------------------
    # Drone
    # Exploration Vertex detection C* start  
    # -------------------------------------------------------- 
    def explore_vertex(self, start):
        x, y = start
        visited = set([start])
    
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        direction_index = 0
    
        drone = self.app.drones[self.app.selected_drone_index]
        drone_id = drone["drone_id"]
    
        exploration_speed = 0.5
        detection_radius = 6  # rayon de détection
    
        def can_move(nx, ny):
            return 0 <= nx < self.app.width and 0 <= ny < self.app.height and self.app.grid[ny][nx] == 0
    
        def Verif_ligne_of_sight(sx, sy, tx, ty, ignore_start=True):
            x0, y0 = int(sx), int(sy)
            x1, y1 = int(tx), int(ty)
        
            dx = abs(x1 - x0)
            dy = abs(y1 - y0)
            sx_step = 1 if x0 < x1 else -1
            sy_step = 1 if y0 < y1 else -1
            err = dx - dy
        
            while True:
                # Ignore la cellule de départ si demandé
                if not (ignore_start and x0 == int(sx) and y0 == int(sy)):
                    if not (0 <= x0 < self.app.width and 0 <= y0 < self.app.height):
                        print("je passe ici")
                        return False
        
                    # 🔸 Vérifie les diagonales bloquantes
                    # (empêche de "voir" à travers un coin)
                    if (x0 > 0 and y0 > 0 and self.app.grid[y0-1][x0] == 1 and self.app.grid[y0][x0-1] == 1):
                        print("non passe ici")

                        return False
                    if (x0 < self.app.width-1 and y0 < self.app.height-1 and
                        self.app.grid[y0+1][x0] == 1 and self.app.grid[y0][x0+1] == 1):
                        return False
        
                if x0 == x1 and y0 == y1:
                    break
        
                e2 = 2 * err
                if e2 > -dy:
                    err -= dy
                    x0 += sx_step
                if e2 < dx:
                    err += dx
                    y0 += sy_step
        
            return True
    
        def vertex_in_range(x, y, radius=2):
            fx, fy = self.app.flag_x, self.app.flag_y
            if abs(fx - x) <= radius and abs(fy - y) <= radius:
                return Verif_ligne_of_sight(x, y, fx, fy)
            return False
    
        def is_wall_vertex(x, y):
            """Détecte les sommets des murs : coins, changements de direction"""
            if self.app.grid[y][x] != 1:
                return False
            
            # Directions cardinales
            N = (x, y-1)
            S = (x, y+1)
            E = (x+1, y)
            W = (x-1, y)
            NE = (x+1, y-1)
            NW = (x-1, y-1)
            SE = (x+1, y+1)
            SW = (x-1, y+1)


            
        # Vérification de validité
            def is_wall(coord):
                cx, cy = coord
                return 0 <= cx < self.app.width and 0 <= cy < self.app.height and self.app.grid[cy][cx] == 1
                    
            patterns = [
                (is_wall(N), is_wall(W), not is_wall(NW)),  # coin haut-gauche
                (is_wall(N), is_wall(E), not is_wall(NE)),  # coin haut-droit
                (is_wall(S), is_wall(W), not is_wall(SW)),  # coin bas-gauche
                (is_wall(S), is_wall(E), not is_wall(SE))   # coin bas-droit
            ]
        
            
            for a, b, diag_free in patterns:
                    if not a and not b and diag_free:
                        return True
            
            # Comptons les voisins vides et pleins autour
            wall_neighbors = 0
            free_neighbors = 0
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.app.width and 0 <= ny < self.app.height:
                    if self.app.grid[ny][nx] == 1:
                        wall_neighbors += 1
                    else:
                        free_neighbors += 1

            if 0 <= wall_neighbors <= 2 and free_neighbors >= 3:
                return True
            return False
                        
        discovered_vertices = set()            
    
        # === Boucle principale d’exploration ===
        for _ in range(self.app.width * self.app.height * 10):
            visited.add((x, y))
    
            # Vérifie la présence du drapeau
            vertex_nearby = vertex_in_range(x, y, detection_radius)
            if vertex_nearby:
                break
    
            # Affiche la zone de détection
            self.app.canvas.delete("detection_zone")
            x0 = (x - detection_radius) * CELL_SIZE
            y0 = (y - detection_radius) * CELL_SIZE
            x1 = (x + detection_radius + 1) * CELL_SIZE
            y1 = (y + detection_radius + 1) * CELL_SIZE
            self.app.canvas.create_rectangle(
                x0, y0, x1, y1,
                outline="#00aaff",
                width=2,
                tags="detection_zone"
            )
            
            for j in range(max(0, y - detection_radius), min(self.app.height, y + detection_radius + 1)):
                for i in range(max(0, x - detection_radius), min(self.app.width, x + detection_radius + 1)):
                    if (i, j) not in discovered_vertices and is_wall_vertex(i, j):
                       # if Verif_ligne_of_sight(x, y, i, j):  # visible et non bloqué
                            discovered_vertices.add((i, j))

                            self.app.canvas.create_oval(
                                i * CELL_SIZE + CELL_SIZE * 0.25,
                                j * CELL_SIZE + CELL_SIZE * 0.25,
                                i * CELL_SIZE + CELL_SIZE * 0.75,
                                j * CELL_SIZE + CELL_SIZE * 0.75,
                                fill="#ff4040", outline="", tags="vertex_permanent"
                            )

    
            # Déplace le drone
            drone["x"], drone["y"] = x, y
            self.app.canvas.coords(drone_id, x * CELL_SIZE + CELL_SIZE/2, y * CELL_SIZE + CELL_SIZE/2)
            self.app.canvas.tag_raise(drone_id)
            self.app.canvas.update_idletasks()
            self.app.root.update()
            time.sleep(exploration_speed)
    
            # Déplacement : droite, avant, gauche, arrière
            moved = False
            for i in [1, 0, -1, 2]:
                next_dir_index = (direction_index + i) % 4
                dx, dy = directions[next_dir_index]
                nx, ny = x + dx, y + dy
                if can_move(nx, ny) and (nx, ny) not in visited:
                    direction_index = next_dir_index
                    x, y = nx, ny
                    moved = True
                    break
    
            if not moved:
                # Recherche BFS vers cellule non visitée
                path = deque([(x, y, [])])
                seen = set([(x, y)])
                found_path = None
                while path:
                    cx, cy, p = path.popleft()
                    if (cx, cy) not in visited and self.app.grid[cy][cx] == 0:
                        found_path = p + [(cx, cy)]
                        break
                    for dx, dy in directions:
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < self.app.width and 0 <= ny < self.app.height and (nx, ny) not in seen and self.app.grid[ny][nx] == 0:
                            seen.add((nx, ny))
                            path.append((nx, ny, p + [(nx, ny)]))
                if found_path:
                    for (nx, ny) in found_path:
                        visited.add((nx, ny))
                        drone["x"], drone["y"] = nx, ny
                        self.app.canvas.coords(drone_id, nx * CELL_SIZE + CELL_SIZE/2, ny * CELL_SIZE + CELL_SIZE/2)
                        self.app.canvas.tag_raise(drone_id)
                        self.app.canvas.update_idletasks()
                        self.app.root.update()
                        time.sleep(exploration_speed)
                    x, y = found_path[-1]
                else:
                    self.app.canvas.delete("detection_zone")
                    break
    def extract_local_free_nodes(self, grid, center, radius=5):
        cx, cy = center
        free_nodes = []
        height = len(grid)
        width = len(grid[0])
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < width and 0 <= ny < height:
                    if grid[ny][nx] == 0:
                        free_nodes.append((nx, ny))
        return free_nodes
                
    
    ## TSP derived from C* ##            
    def explore_Cstar(self, start):
        """Exploration TSP"""
        drone = self.app.drones[self.app.selected_drone_index]
    
        # 1) extraire les noeuds libres
        hole_nodes = self.extract_local_free_nodes(
            self.map_manager.app.grid,
            (drone["x"], drone["y"]),
            radius=10
        )
    
        hole_nodes = self._order(hole_nodes)
    
        n_i = (drone["x"], drone["y"])
        n_i_plus_1 = (self.app.flag_x, self.app.flag_y)
    
        # 3) calcul du chemin Cstar
        path = self.local_planner.compute_Cstar_trajectory(n_i, n_i_plus_1, hole_nodes)
    
        # 4) création du cercle de détection
        if not self.local_planner.detection_circle:
            self.local_planner.create_detection_circle(drone["x"], drone["y"], radius_tiles=6)
    
        # 5) animation continue
        self._animate_Cstar_path(drone, path.copy())
    
    
    def _order(self, nodes):
        """Ordonne les nodes en mode serpentin pour éviter les sauts."""
        if not nodes:
            return nodes
    
        # regroupe par ligne y
        rows = {}
        for (x, y) in nodes:
            rows.setdefault(y, []).append(x)
    
        ordered = []
        for i, y in enumerate(sorted(rows.keys())):
            xs = sorted(rows[y])
            if i % 2 == 1:      # ligne impaire → reverse
                xs = list(reversed(xs))
            for x in xs:
                ordered.append((x, y))
    
        return ordered
    
    
    def _animate_Cstar_path(self, drone, path):
        """Animation incrémentale garantissant aucun téléport."""
        if not path:
            try:
                self.app.canvas.delete("detection_zone")
            except:
                pass
            return
    
        nx, ny = path.pop(0)
    
        # mise à jour logique
        drone["x"], drone["y"] = nx, ny
    
        # mise à jour visuelle
        self.app.canvas.coords(
            drone["drone_id"],
            nx * CELL_SIZE + CELL_SIZE/2,
            ny * CELL_SIZE + CELL_SIZE/2
        )
    
        # cercle sélection
        if self.app.selection_circle and drone == self.app.drones[self.app.selected_drone_index]:
            self.app.canvas.coords(
                self.app.selection_circle,
                nx * CELL_SIZE + 4,
                ny * CELL_SIZE + 4,
                (nx+1) * CELL_SIZE - 4,
                (ny+1) * CELL_SIZE - 4
            )
            self.app.update_coord_text()
    
        # cercle détection
        if self.local_planner.detection_circle:
            self.local_planner.update_detection_circle(nx, ny)
    
        # coverage
        self.local_planner.update_coverage_with_detection(nx, ny)
    
        # drapeau détecté ?
        if self.local_planner.flag_in_range(nx, ny, radius=6):
            direct = self.local_planner.astar((nx, ny), (self.app.flag_x, self.app.flag_y))
            if direct:
                if direct[0] == (nx, ny):
                    direct = direct[1:]
                self.app.root.after(150, lambda: self._animate_Cstar_path(drone, direct))
                return
    
        self.app.root.after(300, lambda: self._animate_Cstar_path(drone, path))
        
        
        
# =======================================================
# 💡 Classe LocalPlanner
# =======================================================

class LocalPlanner:
    def __init__(self, map_manager, drone_manager):
        self.map_manager = map_manager
        self.drone_manager = drone_manager
        self.visited = set()

        # coverage doit être (re)créée à l'init ; si la map change, appeler reset_coverage()
        w = max(1, getattr(map_manager.app, "width", 1))
        h = max(1, getattr(map_manager.app, "height", 1))
        self.coverage = [[0 for _ in range(w)] for _ in range(h)]
        self.detection_circle = None
        self.detection_radius_tiles = 0

    def reset_coverage(self):
        w = max(1, getattr(self.map_manager.app, "width", 1))
        h = max(1, getattr(self.map_manager.app, "height", 1))
        self.coverage = [[0 for _ in range(w)] for _ in range(h)]

    def update_coverage_with_detection(self, x, y):
        """Marque en 'visité' toutes les cases dans le cercle de détection."""
        radius = getattr(self, "detection_radius_tiles", 0)
        grid = self.map_manager.app.grid
        h = len(grid)
        w = len(grid[0])
        self.coverage = [[0 for _ in range(w)] for _ in range(h)]

        for dx in range(-radius, radius+1):
            for dy in range(-radius, radius+1):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < w and 0 <= ny < h):
                    continue
                if grid[ny][nx] == 1:
                    continue
                # marquer VISITÉ
                self.coverage[ny][nx] = 1

    def verif_ligne_of_sight(self, x1, y1, x2, y2):
        grid = self.map_manager.app.grid
        w = self.map_manager.app.width
        h = self.map_manager.app.height

        dx, dy = x2 - x1, y2 - y1
        steps = max(abs(dx), abs(dy))

        if steps == 0:
            return True

        x_inc, y_inc = dx / steps, dy / steps
        cx, cy = x1 + 0.5, y1 + 0.5

        for _ in range(steps):
            cx += x_inc
            cy += y_inc
            gx, gy = int(cx), int(cy)
            if 0 <= gx < w and 0 <= gy < h and grid[gy][gx] == 1:
                return False

        return True

    def flag_in_range(self, x, y, radius=7):
        fx, fy = self.map_manager.app.flag_x, self.map_manager.app.flag_y
        if abs(fx - x) <= radius and abs(fy - y) <= radius:
            return self.verif_ligne_of_sight(x, y, fx, fy)
        return False

    def create_detection_circle(self, x, y, radius_tiles):
        cx = x * CELL_SIZE + CELL_SIZE/2
        cy = y * CELL_SIZE + CELL_SIZE/2
        radius_px = radius_tiles * CELL_SIZE

        # delete old circle if exists
        if hasattr(self, "detection_circle") and self.detection_circle:
            try:
                self.map_manager.app.canvas.delete(self.detection_circle)
            except Exception:
                pass

        circle = self.map_manager.app.canvas.create_oval(
            cx - radius_px, cy - radius_px,
            cx + radius_px, cy + radius_px,
            outline="#ff0000", width=2, tags="detection_zone"
        )

        self.detection_circle = circle
        self.detection_radius_tiles = radius_tiles

    def update_detection_circle(self, x, y):
        if not hasattr(self, "detection_circle") or self.detection_circle is None:
            return
        radius_px = getattr(self, "detection_radius_tiles", 0) * CELL_SIZE
        cx = x * CELL_SIZE + CELL_SIZE/2
        cy = y * CELL_SIZE + CELL_SIZE/2
        self.map_manager.app.canvas.coords(
            self.detection_circle,
            cx - radius_px, cy - radius_px,
            cx + radius_px, cy + radius_px
        )

    def find_next_unvisited_cluster(self, start, max_radius=20):
        sx, sy = start
        w = self.map_manager.app.width
        h = self.map_manager.app.height
        grid = self.map_manager.app.grid

        candidates = []
        for r in range(1, max_radius+1):
            for dx in range(-r, r+1):
                for dy in range(-r, r+1):
                    nx, ny = sx+dx, sy+dy
                    if not (0 <= nx < w and 0 <= ny < h):
                        continue
                    if grid[ny][nx] == 0 and self.coverage[ny][nx] == 0:
                        dist = abs(dx) + abs(dy)
                        candidates.append((dist, (nx, ny)))
            if candidates:
                candidates.sort()
                return candidates[0][1]
        return None
    
    def ensure_coverage_size(self):
      """Make sure self.coverage matches the current grid size.
      Preserve previously marked cells when possible."""
      grid = getattr(self.map_manager.app, "grid", None)
      if grid is None:
          return
      h = len(grid)
      w = len(grid[0]) if h > 0 else 0

      if self.coverage is None or len(self.coverage) != h or (h>0 and len(self.coverage[0]) != w):
          # create new coverage and preserve old marks when possible
          new_cov = [[0 for _ in range(w)] for _ in range(h)]
          if self.coverage:
              old_h = len(self.coverage)
              old_w = len(self.coverage[0]) if old_h>0 else 0
              for y in range(min(h, old_h)):
                  for x in range(min(w, old_w)):
                      new_cov[y][x] = self.coverage[y][x]
          self.coverage = new_cov

      def reset_coverage(self):
          """Force recreation of coverage to current map."""
          self.coverage = None
          self.ensure_coverage_size()
    
      def update_coverage_with_detection(self, x, y):
          """Mark as visited all free cells inside the detection circle.
          This is safe: coverage is ensured to match the grid size."""
          self.ensure_coverage_size()
          radius = getattr(self, "detection_radius_tiles", 0)
          grid = self.map_manager.app.grid
          h = len(grid)
          w = len(grid[0])
    
          # mark cells within circle as visited (1)
          for dx in range(-radius, radius+1):
              for dy in range(-radius, radius+1):
                  nx, ny = x + dx, y + dy
                  if 0 <= nx < w and 0 <= ny < h:
                      if grid[ny][nx] == 0:
                          self.coverage[ny][nx] = 1

    def astar(self, start, goal):
        """A* that is robust to coverage/grid size and uses coverage penalties.
           Returns list of (x,y) from start to goal (inclusive) or [] if none."""
        grid = self.map_manager.app.grid
        self.ensure_coverage_size()   # IMPORTANT: match coverage to grid now

        height = len(grid)
        width = len(grid[0]) if height > 0 else 0

        # quick sanity: if start/goal out of bounds -> return []
        sx, sy = start
        gx, gy = goal
        if not (0 <= sx < width and 0 <= sy < height and 0 <= gx < width and 0 <= gy < height):
            return []

        open_set = [(0, start)]
        came_from = {}
        gscore = {start: 0}
        closed = set()

        def h(a, b):
            return abs(a[0]-b[0]) + abs(a[1]-b[1])

        while open_set:
            _, current = heapq.heappop(open_set)
            if current in closed:
                continue
            if current == goal:
                # reconstruct
                path = []
                cur = current
                while cur in came_from:
                    path.append(cur)
                    cur = came_from[cur]
                path.append(start)
                return list(reversed(path))

            closed.add(current)
            cx, cy = current
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < width and 0 <= ny < height):
                    continue
                if grid[ny][nx] == 1:
                    continue

                # If you want to *prefer* unvisited cells, use coverage as cost:
                # coverage value 0 -> prefer (cost 1), coverage 1-> allowed but slightly penalize (cost 3)
                cov = self.coverage[ny][nx] if (self.coverage and 0 <= ny < len(self.coverage) and 0 <= nx < len(self.coverage[0])) else 0
                penalty = 0
                if cov == 1:
                    penalty = 2   # penalise revisiting visited cell
                elif cov >= 2:
                    penalty = 1   # moderate penalty for detection-zone cells (if you use that)

                tentative_g = gscore[current] + 1 + penalty

                if tentative_g < gscore.get((nx, ny), float("inf")):
                    gscore[(nx, ny)] = tentative_g
                    priority = tentative_g + h((nx, ny), goal)
                    heapq.heappush(open_set, (priority, (nx, ny)))
                    came_from[(nx, ny)] = current

        return []
    def compute_Cstar_trajectory(self, n_i, n_i_plus_1, N_CH_i):
        N_CH_processed = self.append_nodes_for_Cstar(N_CH_i, n_i, n_i_plus_1)
        n_Cstar_s = n_i
        n_Cstar_e = None

        if self.is_exit_reachable(n_i_plus_1, N_CH_i):
            n_Cstar_e = n_i_plus_1
        elif self.is_exit_reachable(n_i, N_CH_i):
            n_Cstar_e = n_i

        path = self.solve_Cstar(N_CH_processed, n_Cstar_s, n_Cstar_e)
        return path

    def append_nodes_for_Cstar(self, N_CH_i, n_i, n_i_plus_1):
        processed_nodes = list(N_CH_i)
        if n_i not in processed_nodes:
            processed_nodes.append(n_i)
        if n_i_plus_1 not in processed_nodes:
            processed_nodes.append(n_i_plus_1)
        return processed_nodes

    def is_exit_reachable(self, node, N_CH_i):
        x, y = node
        grid = self.map_manager.app.grid
        height = len(grid)
        width = len(grid[0])
        for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
            nx, ny = x+dx, y+dy
            if 0 <= nx < width and 0 <= ny < height:
                if grid[ny][nx] == 0 and (nx, ny) not in N_CH_i:
                    return True
        return False

    def solve_Cstar(self, N_CH, n_s, n_e):
        full_path = []
        visited = set()
    
        waypoints = [n_s] + [n for n in N_CH if n != n_s]
        if n_e and n_e not in waypoints:
            waypoints.append(n_e)
    
        current = n_s
        visited.add(current)
        full_path.append(current)
    
        for wp in waypoints[1:]:
            if wp in visited:
                continue
    
            segment = self.astar(current, wp)
            if segment and len(segment) > 1:
                for s in segment[1:]:
                    if s not in visited:
                        full_path.append(s)
                        visited.add(s)
                current = segment[-1]  # mettre à jour current seulement si le segment est valide
            else:
                # impossible d'atteindre wp, on le saute mais current reste inchangé
                print(f"Warning: waypoint {wp} unreachable from {current}")
    
        return full_path
