import tkinter as tk
from tkinter import messagebox
import random
import os
import time
import math

# Constants
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
PLAYER_SIZE = 100       # Smaller collision size
ENEMY_SIZE = 100        # Smaller collision size
BULLET_SIZE = 5
PLAYER_SPEED = 10
BULLET_SPEED = 20
ENEMY_SPEED = 5      # Faster enemy speed
RELOAD_SPEED = 1     # Milliseconds between shots
BULLET_LIFETIME = 1000 # Bullet lifetime in milliseconds
APP_ICON_PATH = r"C:\Users\YOURUSERNAME\Downloads\Bird\Bird.png" # YOURUSERNAME should be replaced with your own username (If you don't know your username go to C:\Users and find your profile)
PLAYER_IMAGE_PATH = r"C:\Users\YOURUSERNAME\Downloads\Bird\Bird.png"
RECORD_FILE = r"C:\Users\YOURUSERNAME\Downloads\Bird\record.bmp"

class HaloBirdGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("HaloBird")
        self.root.attributes('-fullscreen', True)
        
        # Set the app icon if it exists
        if os.path.exists(APP_ICON_PATH):
            icon = tk.PhotoImage(file=APP_ICON_PATH)
            self.root.iconphoto(True, icon)
        
        self.canvas = tk.Canvas(self.root, width=WINDOW_WIDTH, height=WINDOW_HEIGHT, bg="black")
        self.canvas.pack(fill="both", expand=True)
        
        # Load the player image
        if os.path.exists(PLAYER_IMAGE_PATH):
            self.player_img = tk.PhotoImage(file=PLAYER_IMAGE_PATH)
        else:
            messagebox.showerror("Image Not Found", f"Image file not found at: {PLAYER_IMAGE_PATH}")
            return
        
        # Game state variables
        self.game_running = False
        self.paused = False
        self.pause_button = None
        self.pause_menu_buttons = []
        self.keys_pressed = set()  # Tracks keys currently pressed
        self.last_move_vector = (0, -1)  # Default direction (upward)
        
        self.player_x = WINDOW_WIDTH // 2
        self.player_y = WINDOW_HEIGHT // 2
        self.bullets = []  # Each bullet is stored as (bullet_id, x, y, vx, vy)
        self.enemies = []
        self.reload_ready = True
        
        self.start_time = 0
        self.survival_time = 0
        
        self.personal_record = self.load_record()
        self.timer_text = None  # Will display time and record during gameplay
        
        # Bind keyboard events
        self.root.bind("<KeyPress>", self.key_pressed_event)
        self.root.bind("<KeyRelease>", self.key_released_event)
        
        # Start on the start screen
        self.show_start_screen()
        self.main_loop()
        
        # When closing the app, save the record.
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()
    
    def load_record(self):
        try:
            with open(RECORD_FILE, "r") as f:
                record = float(f.read().strip()) * 10
        except Exception:
            record = 0.0
        return record
    
    def save_record(self):
        with open(RECORD_FILE, "w") as f:
            f.write(str(self.personal_record / 10))
    
    def on_close(self):
        self.save_record()
        self.root.destroy()
    
    def show_start_screen(self):
        self.canvas.delete("all")
        # Remove any lingering pause button or menu buttons
        if self.pause_button:
            self.pause_button.destroy()
            self.pause_button = None
        for btn in self.pause_menu_buttons:
            btn.destroy()
        self.pause_menu_buttons = []
        
        # Display a large "Play" button in the center
        play_button = tk.Button(self.root, text="Play", command=self.start_game, font=("Arial", 30), width=20, height=2)
        play_button.place(relx=0.5, rely=0.5, anchor="center")
        
        # Optionally, display the record on the start screen
        record_label = tk.Label(self.root, text=f"Record: {self.personal_record:.1f} s", font=("Arial", 20), bg="black", fg="white")
        record_label.place(relx=0.5, rely=0.6, anchor="center")
    
    def start_game(self):
        # Remove start screen widgets
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Button) and widget["text"] == "Play":
                widget.destroy()
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Label):
                widget.destroy()
                
        self.game_running = True
        self.paused = False
        self.canvas.delete("all")
        
        # Reset game variables
        self.player_x = WINDOW_WIDTH // 2
        self.player_y = WINDOW_HEIGHT // 2
        self.bullets = []
        self.enemies = []
        self.reload_ready = True
        self.keys_pressed.clear()
        self.last_move_vector = (0, -1)
        
        # Create the player and an initial enemy
        self.create_player()
        
        
        # Create a pause button in the top-left corner
        self.pause_button = tk.Button(self.root, text="Pause", command=self.pause_game)
        self.pause_button.place(x=10, y=10)
        
        # Initialize the survival timer
        self.start_time = time.time()
        self.survival_time = 0
        self.timer_text = self.canvas.create_text(WINDOW_WIDTH - 150, 30,
                                                  text=f"Time: 0.0 s  Record: {self.personal_record:.1f} s",
                                                  fill="white", font=("Arial", 20))
        
        # Start the enemy spawning loop
        self.spawn_enemy()
    
    def spawn_enemy(self):
        if self.game_running and not self.paused:
            self.create_enemy()
        if self.game_running:
            self.root.after(5000, self.spawn_enemy)  # Spawn an enemy every 5 seconds
    
    def create_player(self):
        self.player = self.canvas.create_image(self.player_x, self.player_y, image=self.player_img, anchor="center")
    
    def create_enemy(self):
        enemy_x = random.randint(0, WINDOW_WIDTH)
        enemy_y = random.randint(0, WINDOW_HEIGHT)
        enemy = self.canvas.create_image(enemy_x, enemy_y, image=self.player_img, anchor="center")
        self.enemies.append((enemy, enemy_x, enemy_y))
    
    def key_pressed_event(self, event):
        key = event.keysym.lower()
        # Track keys for movement (allows for diagonal input)
        if key in ("w", "a", "s", "d", "up", "down", "left", "right"):
            self.keys_pressed.add(key)
        elif key == "space":
            self.shoot_bullet()
    
    def key_released_event(self, event):
        key = event.keysym.lower()
        if key in self.keys_pressed:
            self.keys_pressed.remove(key)
    
    def shoot_bullet(self):
        if self.reload_ready:
            # Shoot in the direction the player is moving (or last moved)
            dx, dy = self.last_move_vector if self.last_move_vector is not None else (0, -1)
            norm = math.sqrt(dx**2 + dy**2)
            if norm == 0:
                dx, dy = 0, -1
            else:
                dx, dy = dx / norm, dy / norm
            vx = dx * BULLET_SPEED
            vy = dy * BULLET_SPEED
            bullet = self.canvas.create_oval(
                self.player_x - BULLET_SIZE, self.player_y - BULLET_SIZE,
                self.player_x + BULLET_SIZE, self.player_y + BULLET_SIZE,
                fill="yellow"
            )
            self.bullets.append((bullet, self.player_x, self.player_y, vx, vy))
            self.reload_ready = False
            self.root.after(RELOAD_SPEED, self.reload)
            self.root.after(BULLET_LIFETIME, lambda b=bullet: self.remove_bullet(b))
    
    def remove_bullet(self, bullet):
        for bullet_data in self.bullets:
            if bullet_data[0] == bullet:
                self.canvas.delete(bullet)
                self.bullets.remove(bullet_data)
                break
    
    def reload(self):
        self.reload_ready = True
    
    def update_player_position(self):
        dx = 0
        dy = 0
        if "w" in self.keys_pressed or "up" in self.keys_pressed:
            dy -= 1
        if "s" in self.keys_pressed or "down" in self.keys_pressed:
            dy += 1
        if "a" in self.keys_pressed or "left" in self.keys_pressed:
            dx -= 1
        if "d" in self.keys_pressed or "right" in self.keys_pressed:
            dx += 1
        
        if dx != 0 or dy != 0:
            norm = math.sqrt(dx**2 + dy**2)
            dx = dx / norm
            dy = dy / norm
            self.last_move_vector = (dx, dy)
            self.player_x = max(0, min(WINDOW_WIDTH, self.player_x + dx * PLAYER_SPEED))
            self.player_y = max(0, min(WINDOW_HEIGHT, self.player_y + dy * PLAYER_SPEED))
            self.canvas.coords(self.player, self.player_x, self.player_y)
    
    def update_bullets(self):
        new_bullets = []
        for bullet, x, y, vx, vy in self.bullets:
            new_x = x + vx
            new_y = y + vy
            self.canvas.coords(bullet, new_x - BULLET_SIZE, new_y - BULLET_SIZE,
                               new_x + BULLET_SIZE, new_y + BULLET_SIZE)
            if new_x < 0 or new_x > WINDOW_WIDTH or new_y < 0 or new_y > WINDOW_HEIGHT:
                self.canvas.delete(bullet)
            else:
                new_bullets.append((bullet, new_x, new_y, vx, vy))
        self.bullets = new_bullets
    
    def update_enemies(self):
        for i, (enemy, x, y) in enumerate(self.enemies[:]):
            dx = self.player_x - x
            dy = self.player_y - y
            dist = math.sqrt(dx**2 + dy**2)
            if dist != 0:
                move_x = (dx / dist) * ENEMY_SPEED
                move_y = (dy / dist) * ENEMY_SPEED
            else:
                move_x, move_y = 0, 0
            x += move_x
            y += move_y
            self.canvas.coords(enemy, x, y)
            self.enemies[i] = (enemy, x, y)
            if self.check_collision(self.player_x, self.player_y, x, y):
                self.game_over()
    
    def check_collision(self, x1, y1, x2, y2):
        return abs(x1 - x2) < PLAYER_SIZE and abs(y1 - y2) < PLAYER_SIZE
    
    def pause_game(self):
        self.paused = True
        if self.pause_button:
            self.pause_button.config(state="disabled")
        # Create Resume and Quit buttons in the center of the screen
        resume_btn = tk.Button(self.root, text="Resume", command=self.resume_game, font=("Arial", 20), width=10, height=2)
        resume_btn.place(relx=0.5, rely=0.4, anchor="center")
        quit_btn = tk.Button(self.root, text="Quit", command=self.quit_game, font=("Arial", 20), width=10, height=2)
        quit_btn.place(relx=0.5, rely=0.6, anchor="center")
        self.pause_menu_buttons.extend([resume_btn, quit_btn])
    
    def resume_game(self):
        self.paused = False
        for btn in self.pause_menu_buttons:
            btn.destroy()
        self.pause_menu_buttons = []
        if self.pause_button:
            self.pause_button.config(state="normal")
    
    def quit_game(self):
        self.paused = False
        for btn in self.pause_menu_buttons:
            btn.destroy()
        self.pause_menu_buttons = []
        self.game_over()
    
    def game_over(self):
        self.canvas.delete("all")
        self.game_running = False
        if self.pause_button:
            self.pause_button.destroy()
            self.pause_button = None
        # Update personal record if needed
        if self.survival_time > self.personal_record:
            self.personal_record = self.survival_time
            self.save_record()
        self.show_start_screen()
    
    def main_loop(self):
        if self.game_running and not self.paused:
            self.update_player_position()
            self.update_bullets()
            self.update_enemies()
            # Update survival timer
            current_time = time.time()
            self.survival_time = current_time - self.start_time
            if self.timer_text is not None:
                self.canvas.itemconfig(self.timer_text,
                                       text=f"Time: {self.survival_time:.1f} s  Record: {self.personal_record:.1f} s")
        self.root.after(16, self.main_loop)

if __name__ == "__main__":
    HaloBirdGame()
