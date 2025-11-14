from tkinter import messagebox
from tkinter import ttk
import time
import tkinter as tk
from algorithms.exploration import Exploration
from algorithms.pathfinding import Pathfinding
from models.drone_manager import DroneManager
from models.map_manager import MapManager

CELL_SIZE = 13
DEFAULT_WIDTH = 35  
DEFAULT_HEIGHT = 35
OBSTACLE_RATIO = 0.15

class Panel_Control:
    def __init__(self, app, root):
        
        ## PANEL ##
        self.app = app       
        self.root = root
        self.root.title("Simulation Algorithmie pour Drones")
        self.map_manager = MapManager(self)
        self.drone_manager = DroneManager(self, map_manager=self.map_manager)
        
        self.explorer = Exploration(self)
        self.pathfinding = Pathfinding(self)

        
        # === FRAME PRINCIPALE
        main_frame = tk.Frame(root)
        main_frame.pack(fill="both", expand=True)

        # --- left: control_frame
        control_frame = tk.Frame(main_frame)
        control_frame.pack(side="left", anchor="nw", padx=10, pady=5)

        tk.Label(control_frame, text="Largeur :").pack(pady=2)
        self.width_entry = tk.Entry(control_frame, width=5)
        self.width_entry.insert(0, str(DEFAULT_WIDTH))
        self.width_entry.pack(padx=5)

        tk.Label(control_frame, text="Hauteur :").pack(pady=2)
        self.height_entry = tk.Entry(control_frame, width=5)
        self.height_entry.insert(0, str(DEFAULT_HEIGHT))
        self.height_entry.pack(pady=5)
        
        tk.Button(control_frame, text="Générer", command=self.map_manager.generate_map_and_draw).pack(fill="x", pady=35)

        # === Menu déroulant pour le choix d'algorithme ===
        tk.Label(control_frame, text="Choisir un Algo Path finding :").pack(pady=5)
        
        self.algo_choice = ttk.Combobox(
            control_frame,
            values=["A*", "Dijkstra", "Greedy"],
            state="readonly",
            width=15
        )
        self.algo_choice.current(0)  # Sélectionne A* par défaut
        self.algo_choice.pack(pady=5)
        
        # === Bouton pour exécuter l'algorithme sélectionné ===
        tk.Button(control_frame, text="Lancer Algo Path finding", command=self.run_selected_algorithm).pack(fill="x", pady=13)

        
        # === Menu déroulant pour le search d'algorithme ===
        tk.Label(control_frame, text="Choisir un Algo d'exploration :").pack(pady=5)
                
        self.algo_search_choice = ttk.Combobox(
            control_frame,
            values=["Exploration Classique","Exploration Dichotomique","Vertex Detection","Exploration Cstar"],
            state="readonly",
            width=25
        )
        self.algo_search_choice.current(0)  # Sélectionne A* par défaut
        self.algo_search_choice.pack(pady=5)
        
        tk.Button(control_frame, text="Lancer Algo exploration", command=self.run_search_algorithm).pack(fill="x", pady=13)
        
        tk.Button(control_frame, text="Ajouter drone", command=self.drone_manager.enable_add_drone_mode).pack(fill="x", pady=25)
        
        # BOUTON RESET
        tk.Button(control_frame, text="Reset Drone", command=self.drone_manager.reset_selected_drone).pack(fill="x", pady=13)

        tk.Button(control_frame, text="Importer carte Batiment", command=self.map_manager.load_map_from_bmp).pack(fill="x", pady=13)
        

        
        status_frame = tk.Frame(root, relief=tk.SUNKEN, borderwidth=1)
        status_frame.pack(side="bottom", anchor="sw", fill="x")
        
        tk.Button(control_frame, text="Fermer", command=root.destroy).pack(fill="x", pady=13)

        self.coord_label = tk.Label(status_frame, text="", font=("Arial", 12, "bold"), fg="blue")
        self.coord_label.pack(side="left", padx=10, pady=2)
        
        
        # --- center: canvas container to center the map
        center_frame = tk.Frame(main_frame)
        center_frame.pack(side="left", expand=True, fill="both")
        
        # inside center_frame, use place() to keep canvas centered
        self.canvas = tk.Canvas(center_frame, bg="white")
        self.canvas.place(relx=0.5, rely=0.5, anchor="center")
        
        center_frame.bind("<Configure>", lambda e: self.canvas.place(relx=0.5, rely=0.5, anchor="center"))


        # --- right: stats_frame
        stats_frame = tk.Frame(main_frame)
        stats_frame.pack(side="right", fill="y", padx=10)
        tk.Label(stats_frame, text="⏱ Temps par drone", font=("Arial", 12, "bold")).pack(pady=5)
        self.time_listbox = tk.Listbox(stats_frame, width=40, height=20, font=("Courier", 10))
        self.time_listbox.pack(fill="y", expand=True, pady=5)

        # === Données drones ===
        self.drones = []
        self.selected_drone_index = None
        self.selection_circle = None
        self.adding_drone_mode = False

        # === Bind souris et clavier ===
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)

        moves = {
            "<z>": (0, -1),
            "<s>": (0, 1),
            "<q>": (-1, 0),
            "<d>": (1, 0),
            "a": (-1, -1),
            "e": (1, -1),
            "q": (-1, 1),
            "d": (1, 1)
        }
        for key, (dx, dy) in moves.items():
            self.root.bind(key, lambda e, dx=dx, dy=dy: self.drone_manager.move_selected_drone(dx, dy))

        # === Autres ===
        self.path_lines = []
        self.map_manager.generate_map_and_draw()

        # Plein écran
        self.root.attributes("-fullscreen", True)
        self.root.bind("<Escape>", lambda e: self.root.attributes("-fullscreen", False))

    # --------------------------------------------------------
    # Menu Deroulant
    # --------------------------------------------------------
    #Path Finding
    def run_selected_algorithm(self):
        """Exécute l'algorithme choisi dans le menu déroulant."""
        if self.selected_drone_index is None:
            messagebox.showwarning("Info", "Aucun drone sélectionné.")
            return
    
        algo = self.algo_choice.get()
        if algo == "A*":
            self.run_pathfinding("A*")
        elif algo == "Dijkstra":
            self.run_pathfinding("Dijkstra")
        elif algo == "Greedy":
            self.run_pathfinding("Greedy")
        else:
            messagebox.showerror("Erreur", "Algorithme inconnu.")
            
    def run_search_algorithm(self):
        """Exécute l'algorithme d'exploration sélectionné."""
        if self.selected_drone_index is None:
            messagebox.showwarning("Info", "Aucun drone sélectionné.")
            return
    
        algo_search = self.algo_search_choice.get()
        drone = self.drones[self.selected_drone_index]
        start = (drone["x"], drone["y"])
    
        # Efface les précédentes explorations
        self.canvas.delete("explored")
    
        if algo_search == "Exploration Classique":
            self.run_pathfinding("Exploration Classique")
        elif algo_search == "Exploration Dichotomique":
            self.run_pathfinding("Exploration Dichotomique")
        elif algo_search == "Vertex Detection":
            self.run_pathfinding("Vertex Detection")
        elif algo_search == "Exploration Cstar":
            self.run_pathfinding("Exploration Cstar")
        else:
            messagebox.showerror("Erreur", f"Algorithme d'exploration '{algo_search}' non reconnu.")
            
    
    # --------------------------------------------------------
    # Mise à jour du texte des coordonnées (drone)
    # --------------------------------------------------------
    def update_coord_text(self):
        if self.selected_drone_index is not None:
            drone = self.drones[self.selected_drone_index]
            self.coord_label.config(text=f"Drone : x={drone['x']} | y={drone['y']}")
        else:
            self.coord_label.config(text="")
    
    # --------------------------------------------------------
    # Mouvement souris : affiche coordonnées souris (+ drone)
    # --------------------------------------------------------
    def on_mouse_move(self, event):
        x = event.x // CELL_SIZE
        y = event.y // CELL_SIZE
        if not (0 <= x < getattr(self, "width", 0) and 0 <= y < getattr(self, "height", 0)):
            return
    
        if self.selected_drone_index is not None:
            drone = self.drones[self.selected_drone_index]
            self.coord_label.config(
                text=f"Souris : x={x}, y={y}   |   Drone : x={drone['x']}, y={drone['y']}"
            )
        else:
            self.coord_label.config(text=f"Souris : x={x}, y={y}")
    
    def on_canvas_click(self, event):
        x = event.x // CELL_SIZE
        y = event.y // CELL_SIZE
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
    
        if self.adding_drone_mode:
            if self.grid[y][x] == 1:
                messagebox.showerror("Erreur", "Impossible de placer le drone sur un obstacle.")
                return
            self.drone_manager.add_drone(x, y)
            self.adding_drone_mode = False
            self.canvas.config(cursor="arrow")
            return
    
        # Sélection d'un drone
        for i, drone in enumerate(self.drones):
            dx = event.x - (drone["x"] * CELL_SIZE + CELL_SIZE / 2)
            dy = event.y - (drone["y"] * CELL_SIZE + CELL_SIZE / 2)
            if abs(dx) < CELL_SIZE / 2 and abs(dy) < CELL_SIZE / 2:
                self.drone_manager.select_drone(i)
                return
    
        # Désélection
        self.selected_drone_index = None
        if self.selection_circle:
            try:
                self.canvas.delete(self.selection_circle)
            except Exception:
                pass
            self.selection_circle = None
        self.update_coord_text()
        
    # --------------------------------------------------------
    # Lancement Algo
    # --------------------------------------------------------
    def auto_path_selected_drone_astar(self):
        print("Hello")
        self.run_pathfinding("A*")

    def auto_path_selected_drone_dijkstra(self):
        self.run_pathfinding("Dijkstra")
        
    def auto_path_selected_drone_greedy(self):
        self.run_pathfinding("Greedy")
        
    def Explore_Environnement_selected_drone(self):
        self.run_pathfinding("Exploration Classique")
        
    def Explore_Vertex(self):
        self.run_pathfinding("Vertex Detection")
        
    def Explore_Envir_Dichotomic(self):
        self.run_pathfinding("Exploration Dichotomique")
        
    def Explore_Envir_Cstar(self):
        self.run_pathfinding("Exploration Cstar")

    def run_pathfinding(self, algo_name):
        if self.selected_drone_index is None:
            messagebox.showwarning("Info", "Aucun drone sélectionné.")
            return
        drone = self.drones[self.selected_drone_index]
        start = (drone["x"], drone["y"])
        
        if "has_flag" in drone and drone["has_flag"]:
            goal = (drone["start_x"], drone["start_y"])
        else:
            goal = (self.flag_x, self.flag_y)
        
        # Cas des algos qui retournent un path (A*, Dijkstra, Greedy)
        if algo_name == "A*":
            t0 = time.perf_counter()
            path = self.pathfinding.find_path_astar(start, goal)
            calc_elapsed = time.perf_counter() - t0
    
            if not path:
                messagebox.showwarning(algo_name, "Aucun chemin trouvé.")
                return
    
            path_len = max(0, len(path) - 1)
            # Insère ligne chrono calcul
            self.time_listbox.insert(
                tk.END,
                f"Drone {self.selected_drone_index+1:<2} → {algo_name:<12} calc = {calc_elapsed:.4f}s  pas = {path_len}"
            )
    
            # Prépare et démarre animation (mesure anim)
            self._move_start = time.perf_counter()
            self._move_algo_name = algo_name
            self._move_path_len = path_len
            self.drone_manager.animate_drone_path(drone, list(path))
            return
    
        if algo_name == "Dijkstra":
            t0 = time.perf_counter()
            path = self.pathfinding.find_path_dijkstra(start, goal)
            calc_elapsed = time.perf_counter() - t0
    
            if not path:
                messagebox.showwarning(algo_name, "Aucun chemin trouvé.")
                return
    
            path_len = max(0, len(path) - 1)
            self.time_listbox.insert(
                tk.END,
                f"Drone {self.selected_drone_index+1:<2} → {algo_name:<12} calc = {calc_elapsed:.4f}s  pas = {path_len}"
            )
    
            self._move_start = time.perf_counter()
            self._move_algo_name = algo_name
            self._move_path_len = path_len
            self.drone_manager.animate_drone_path(drone, list(path))
            return
    
        if algo_name == "Greedy":

            t0 = time.perf_counter()
            path = self.pathfinding.find_path_greedy(start, goal)
            calc_elapsed = time.perf_counter() - t0
    
            if not path:
                messagebox.showwarning(algo_name, "Aucun chemin trouvé.")
                return
    
            path_len = max(0, len(path) - 1)
            self.time_listbox.insert(
                tk.END,
                f"Drone {self.selected_drone_index+1:<2} → {algo_name:<12} calc = {calc_elapsed:.4f}s  pas = {path_len}"
            )
    
            self._move_start = time.perf_counter()
            self._move_algo_name = algo_name
            self._move_path_len = path_len
            self.drone_manager.animate_drone_path(drone, list(path))
            return
    
        # ------------------------------------------------
        # Cas des algos d'exploration qui animent eux-mêmes
        # ------------------------------------------------
        if algo_name == "Exploration Classique" or algo_name == "Exploration Dichotomique" or algo_name == "Vertex Detection" or algo_name == "Exploration Cstar":
            # On mesure le temps total de l'appel (mais l'exploration renvoie aussi ses propres mesures)
            t0 = time.perf_counter()
            if algo_name == "Exploration Classique":
                result = self.explorer.explore_classic(start)
            elif algo_name == "Vertex Detection":
                result = self.explorer.explore_vertex(start)
            elif algo_name == "Exploration Cstar":
                result = self.explorer.explore_Cstar(start)
            else:
                result = self.explorer.explore_dichotomic(start)
            total_elapsed = time.perf_counter() - t0
        
            # result doit contenir (visited_count, movement_time, calc_time, total_time)
            if isinstance(result, tuple) and len(result) >= 4:
                visited_count, movement_time, calc_time, total_time = result[:4]
                if algo_name == "Exploration Classique":
                    pretty_name = "Explo Classic" 
                elif algo_name == "Exploration Dichotomique":
                    pretty_name = "Explo Dichotomique"
                elif algo_name == "Vertex Detection":
                    pretty_name = "Explo Vertex"
                else:
                    pretty_name = "Explo Cstar"
                # Affiche de façon lisible : calc + mouvement + total + visited
                self.time_listbox.insert(
                    tk.END,
                    f"Drone {self.selected_drone_index+1:<2} → {pretty_name:<12} calc = {total_elapsed:.4f}s  move = {movement_time:.4f}s  total = {total_time:.4f}s  visited = {visited_count}"
                )
            else:
                # fallback : affiche le total mesuré localement
                pretty_name = "Explo Classic" if algo_name == "Exploration Classique" else "Explo Dichotomique"
                self.time_listbox.insert(
                    tk.END,
                    f"Drone {self.selected_drone_index+1:<2} → {pretty_name:<12} total = {total_elapsed:.4f}s"
                )
        
            try:
                self.root.update_idletasks()
            except Exception:
                pass
        
            self.time_listbox.insert(tk.END, "")
            return
    
        # Fallback : si on arrive là, on essaye Greedy par défaut
        t0 = time.perf_counter()
        path = self.pathfinding.find_path_greedy(start, goal)
        calc_elapsed = time.perf_counter() - t0
    
        if not path:
            messagebox.showwarning(algo_name, "Aucun chemin trouvé.")
            return
    
        path_len = max(0, len(path) - 1)
        self.time_listbox.insert(
            tk.END,
            f"Drone {self.selected_drone_index+1:<2} → {'Greedy':<12} calc = {calc_elapsed:.4f}s  pas = {path_len}"
        )
        self._move_start = time.perf_counter()
        self._move_algo_name = "Greedy"
        self._move_path_len = path_len
        self.drone_manager.animate_drone_path(drone, list(path))