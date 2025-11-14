from tkinter import messagebox
from tkinter import filedialog
from PIL import Image, ImageTk
import os
import random
import tkinter as tk

CELL_SIZE = 13
DEFAULT_WIDTH = 35
DEFAULT_HEIGHT = 35
OBSTACLE_RATIO = 0.15

class MapManager:
    def __init__(self, app):
        self.app = app
        self.drone_manager = None

        # === Chemin absolu des images ===
        SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
        drone_path = os.path.join(SCRIPT_DIR, "../img/drone.png")
        flag_path = os.path.join(SCRIPT_DIR, "../img/flag.png")
        start_point = os.path.join(SCRIPT_DIR, "../img/Personnages.png")

        # === Chargement images (gérer exceptions si fichiers manquants) ===
        try:
            drone_img = ImageTk.PhotoImage(Image.open(drone_path).resize((CELL_SIZE, CELL_SIZE)))
            flag_img = ImageTk.PhotoImage(Image.open(flag_path).resize((CELL_SIZE, CELL_SIZE)))
            start_img = ImageTk.PhotoImage(Image.open(start_point).resize((CELL_SIZE, CELL_SIZE)))
        except Exception as e:
            messagebox.showerror("Erreur image", f"Erreur lors du chargement des images: {e}")
            # créer des placeholders simples pour éviter de planter
            drone_img = None
            flag_img = None
            start_img = None

        # === Stocker les images SUR l'objet app pour que d'autres modules y accèdent facilement ===
        self.app.drone_img = drone_img
        self.app.flag_img = flag_img
        self.app.start_point = start_img

    # --------------------------------------------------------
    # Generation map via Bitmap (noir ou blanc)
    # --------------------------------------------------------
    def load_map_from_bmp(self):
        file_path = filedialog.askopenfilename(
            title="Choisir une image BMP",
            filetypes=[("Image BMP", "*.bmp"), ("Tous fichiers", "*.*")]
        )
        if not file_path:
            return

        try:
            img = Image.open(file_path).convert("L")
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir l'image : {e}")
            return

        original_width, original_height = img.size
        SCALE_FACTOR = 11
        new_width = max(1, original_width // SCALE_FACTOR)
        new_height = max(1, original_height // SCALE_FACTOR)

        img = img.resize((new_width, new_height), Image.Resampling.NEAREST)
        width, height = img.size
        pixels = img.load()

        grid = []
        for y in range(height):
            row = []
            for x in range(width):
                value = pixels[x, y]
                row.append(1 if value < 128 else 0)
            grid.append(row)

        self.app.width, self.app.height = width, height
        self.app.grid = grid

        self.app.canvas.config(width=self.app.width * CELL_SIZE, height=self.app.height * CELL_SIZE)

        # Reset UI state
        self.app.canvas.delete("all")
        self.app.drones.clear()
        self.app.path_lines.clear()
        self.app.selection_circle = None
        self.app.selected_drone_index = None
        self.app.update_coord_text()
        self.app.time_listbox.delete(0, tk.END)

        free_cells = [(x, y) for y in range(self.app.height) for x in range(self.app.width) if self.app.grid[y][x] == 0]
        if not free_cells:
            messagebox.showwarning("Erreur", "Aucune zone libre trouvée dans l'image !")
            return
        self.app.flag_x, self.app.flag_y = random.choice(free_cells)

        # Dessiner la carte + drapeau
        self.draw_map()
        if self.app.flag_img:
            self.app.flag_canvas = self.app.canvas.create_image(
                self.app.flag_x * CELL_SIZE + CELL_SIZE / 2,
                self.app.flag_y * CELL_SIZE + CELL_SIZE / 2,
                image=self.app.flag_img
            )

        # Si drone_manager est disponible, ajouter un drone par défaut
        if self.app.drone_manager is not None:
            self.app.drone_manager.add_drone(4, 2)

    # --------------------------------------------------------
    # Génération carte aléatoire
    # --------------------------------------------------------
    def generate_map_and_draw(self):
        try:
            self.app.width = max(5, int(self.app.width_entry.get()))
        except Exception:
            self.app.width = DEFAULT_WIDTH
        try:
            self.app.height = max(5, int(self.app.height_entry.get()))
        except Exception:
            self.app.height = DEFAULT_HEIGHT

        self.app.canvas.config(width=self.app.width * CELL_SIZE, height=self.app.height * CELL_SIZE)
        self.app.grid = [[0 for _ in range(self.app.width)] for _ in range(self.app.height)]

        for y in range(self.app.height):
            for x in range(self.app.width):
                if x == 0 or y == 0 or x == self.app.width - 1 or y == self.app.height - 1:
                    self.app.grid[y][x] = 1

        num_obstacles = int((self.app.width - 2) * (self.app.height - 2) * OBSTACLE_RATIO)
        for _ in range(num_obstacles):
            while True:
                x, y = random.randint(1, self.app.width - 2), random.randint(1, self.app.height - 2)
                if self.app.grid[y][x] == 0:
                    self.app.grid[y][x] = 1
                    break

        free_cells = [(x, y) for y in range(self.app.height) for x in range(self.app.width) if self.app.grid[y][x] == 0]
        self.app.flag_x, self.app.flag_y = random.choice(free_cells)

        # Réinitialisation UI
        self.app.canvas.delete("all")
        self.app.drones.clear()
        self.app.path_lines.clear()
        self.app.selection_circle = None
        self.app.selected_drone_index = None
        self.app.update_coord_text()
        self.app.time_listbox.delete(0, tk.END)

        # Dessin carte + flag
        self.draw_map()
        if self.app.flag_img:
            self.app.flag_canvas = self.app.canvas.create_image(
                self.app.flag_x * CELL_SIZE + CELL_SIZE / 2,
                self.app.flag_y * CELL_SIZE + CELL_SIZE / 2,
                image=self.app.flag_img
            )

        # Drone par défaut : utiliser l'instance drone_manager sur app si disponible
        if hasattr(self.app, "drone_manager") and self.app.drone_manager is not None:
            if self.app.grid[1][1] != 1:
                self.app.drone_manager.add_drone(1, 1)
            else:
                self.app.drone_manager.add_drone(1, 2)

    def draw_map(self):
        self.app.canvas.delete("grid")
        for y, row in enumerate(self.app.grid):
            for x, cell in enumerate(row):
                color = "#333" if cell == 1 else "#f4f4f4"
                self.app.canvas.create_rectangle(
                    x * CELL_SIZE, y * CELL_SIZE,
                    (x + 1) * CELL_SIZE, (y + 1) * CELL_SIZE,
                    fill=color, outline="grey", tags=("grid",)
                )

        # re-place drones images and selection circle if any
        for drone in self.app.drones:
            if "drone_id" in drone:
                try:
                    self.app.canvas.coords(drone["drone_id"],
                                           drone["x"] * CELL_SIZE + CELL_SIZE / 2,
                                           drone["y"] * CELL_SIZE + CELL_SIZE / 2)
                except Exception:
                    drone["drone_id"] = self.app.canvas.create_image(
                        drone["x"] * CELL_SIZE + CELL_SIZE / 2,
                        drone["y"] * CELL_SIZE + CELL_SIZE / 2,
                        image=self.app.drone_img
                    )
            else:
                drone["drone_id"] = self.app.canvas.create_image(
                    drone["x"] * CELL_SIZE + CELL_SIZE / 2,
                    drone["y"] * CELL_SIZE + CELL_SIZE / 2,
                    image=self.app.drone_img
                )

        if self.app.selection_circle and self.app.selected_drone_index is not None:
            d = self.app.drones[self.app.selected_drone_index]
            try:
                self.app.canvas.coords(
                    self.app.selection_circle,
                    d["x"] * CELL_SIZE + 4,
                    d["y"] * CELL_SIZE + 4,
                    (d["x"] + 1) * CELL_SIZE - 4,
                    (d["y"] + 1) * CELL_SIZE - 4
                )
            except Exception:
                pass
