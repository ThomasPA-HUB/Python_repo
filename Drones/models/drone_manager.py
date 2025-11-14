from tkinter import messagebox
import tkinter as tk
import time

CELL_SIZE = 13

class DroneManager:
    def __init__(self, app, map_manager=None):
        self.app = app
        self.map_manager = map_manager

        # === Variables pour chrono animation ===
        self._move_start = None
        self._move_algo_name = None
        self._move_path_len = 0
        
    # --------------------------------------------------------
    # Gestion drones
    # --------------------------------------------------------
    def add_drone(self, x, y):
        # utiliser les images présentes sur app (assignées par MapManager)
        start_img = getattr(self.app, "start_point", None)
        drone_img = getattr(self.app, "drone_img", None)

        # Image start (si disponible)
        start_id = None
        if start_img is not None:
            start_id = self.app.canvas.create_image(
                x * CELL_SIZE + CELL_SIZE / 2,
                y * CELL_SIZE + CELL_SIZE / 2,
                image=start_img
            )

        # Image drone
        drone_id = None
        if drone_img is not None:
            drone_id = self.app.canvas.create_image(
                x * CELL_SIZE + CELL_SIZE / 2,
                y * CELL_SIZE + CELL_SIZE / 2,
                image=drone_img
            )
        else:
            # si pas d'image, on peut dessiner un rectangle temporaire
            drone_id = self.app.canvas.create_rectangle(
                x * CELL_SIZE + 2, y * CELL_SIZE + 2,
                (x + 1) * CELL_SIZE - 2, (y + 1) * CELL_SIZE - 2,
                fill="red", tags=("drone",)
            )

        drone_data = {
            "x": x,
            "y": y,
            "start_x": x,
            "start_y": y,
            "drone_id": drone_id,
            "start_id": start_id,
            "path": [],
            "visited": set()
        }
        self.app.drones.append(drone_data)
        self.select_drone(len(self.app.drones) - 1)

    # --------------------------------------------------------
    # Déplacement manuel du drone sélectionné
    # --------------------------------------------------------
    def move_selected_drone(self, dx, dy):
        if self.app.selected_drone_index is None:
            return
        drone = self.app.drones[self.app.selected_drone_index]
        new_x, new_y = drone["x"] + dx, drone["y"] + dy
        if not (0 <= new_x < self.app.width and 0 <= new_y < self.app.height):
            return
        if self.app.grid[new_y][new_x] == 1:
            return
        drone["x"], drone["y"] = new_x, new_y
        self.app.canvas.coords(drone["drone_id"],
                               new_x * CELL_SIZE + CELL_SIZE / 2,
                               new_y * CELL_SIZE + CELL_SIZE / 2)
        if self.app.selection_circle:
            self.app.canvas.coords(
                self.app.selection_circle,
                new_x * CELL_SIZE + 4,
                new_y * CELL_SIZE + 4,
                (new_x + 1) * CELL_SIZE - 4,
                (new_y + 1) * CELL_SIZE - 4
            )
        self.app.update_coord_text()

    # --------------------------------------------------------
    # Reset du drone sélectionné : retour position initiale
    # --------------------------------------------------------
    def reset_selected_drone(self):
        if self.app.selected_drone_index is None:
            messagebox.showinfo("Reset", "Aucun drone sélectionné.")
            return

        drone = self.app.drones[self.app.selected_drone_index]
        if "start_x" not in drone or "start_y" not in drone:
            messagebox.showwarning("Reset", "Position de départ non enregistrée.")
            return

        self.app.canvas.delete("trail")
        drone["x"] = drone["start_x"]
        drone["y"] = drone["start_y"]
        self.app.canvas.coords(
            drone["drone_id"],
            drone["x"] * CELL_SIZE + CELL_SIZE / 2,
            drone["y"] * CELL_SIZE + CELL_SIZE / 2
        )

        if self.app.selection_circle:
            self.app.canvas.coords(
                self.app.selection_circle,
                drone["x"] * CELL_SIZE + 4,
                drone["y"] * CELL_SIZE + 4,
                (drone["x"] + 1) * CELL_SIZE - 4,
                (drone["y"] + 1) * CELL_SIZE - 4
            )

        self.app.time_listbox.delete(0, tk.END)
        self.app.canvas.delete("visited")
        self.app.canvas.delete("path")
        self.app.update_coord_text()

    def enable_add_drone_mode(self):
        self.app.adding_drone_mode = True
        self.app.canvas.config(cursor="crosshair")

    def select_drone(self, index):
        self.app.selected_drone_index = index
        drone = self.app.drones[index]
        if self.app.selection_circle:
            try:
                self.app.canvas.delete(self.app.selection_circle)
            except Exception:
                pass
        self.app.selection_circle = self.app.canvas.create_oval(
            drone["x"] * CELL_SIZE + 4,
            drone["y"] * CELL_SIZE + 4,
            (drone["x"] + 1) * CELL_SIZE - 4,
            (drone["y"] + 1) * CELL_SIZE - 4,
            outline="blue", width=3
        )
        self.app.update_coord_text()
    
    # --------------------------------------------------------
    # Animation du déplacement (mesure temps réel d'animation)
    # --------------------------------------------------------
    def animate_drone_path(self, drone, path):
        if not path:
            # animation terminée, calcule le temps de mouvement
            if self._move_start is not None:
                move_elapsed = time.perf_counter() - self._move_start
                move_str = f"Temps écoulé =>  {move_elapsed :.3f} s"
                self.time_listbox.insert(tk.END, move_str)
                self.time_listbox.insert(tk.END, "")  # ligne vide
    
            self._move_start = None
            self._move_algo_name = None
            self._move_path_len = 0
            return
    
        # prochaine case
        next_pos = path.pop(0)
    
        # si même position, saute
        if (drone["x"], drone["y"]) == next_pos:
            self.app.root.after(1, lambda: self.animate_drone_path(drone, path))
            return
    
        #  colorier la case actuelle en rouge pâle
        #self.canvas.create_rectangle(
        #    drone["x"] * CELL_SIZE, drone["y"] * CELL_SIZE,
        #    (drone["x"] + 1) * CELL_SIZE, (drone["y"] + 1) * CELL_SIZE,
        #    fill="#ff9999", outline="grey", tags=("trail",)
        #)
    
        # déplacer le drone
        drone["x"], drone["y"] = next_pos
        self.app.canvas.coords(
            drone["drone_id"],
            drone["x"] * CELL_SIZE + CELL_SIZE / 2,
            drone["y"] * CELL_SIZE + CELL_SIZE / 2
        )
    
        # update cercle de sélection
        if self.app.selection_circle and drone == self.app.drones[self.app.selected_drone_index]:
            self.app.canvas.coords(
                self.app.selection_circle,
                drone["x"] * CELL_SIZE + 4,
                drone["y"] * CELL_SIZE + 4,
                (drone["x"] + 1) * CELL_SIZE - 4,
                (drone["y"] + 1) * CELL_SIZE - 4
        )
        if drone == self.app.drones[self.app.selected_drone_index]:
            self.app.update_coord_text()

        # délai entre étapes : 150 ms
        self.app.root.after(150, lambda: self.animate_drone_path(drone, path))
