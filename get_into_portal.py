import tkinter as tk
import random
import math

win = tk.Tk()

# --- Constants ---
WIDTH = 1280
HEIGHT = 720
SHIP_SIZE = 20
SHIP_THRUST = 0.2
SHIP_ROTATION_SPEED = 0.1 # radians per frame
SHIP_DRAG = 0.99
ASTEROID_COUNT = 8
ASTEROID_MIN_SIZE = 20
ASTEROID_MAX_SIZE = 50
ASTEROID_SPEED = 2
PLANET_SIZE = 80
BLACK_HOLE_COUNT = 2
BLACK_HOLE_RADIUS = 30
BLACK_HOLE_GRAVITY_RADIUS = 150
BLACK_HOLE_GRAVITY_PULL = 0.05
STAR_COUNT = 100

GAME_SPEED = 1000 // 60 # Milliseconds per frame (approx 60 FPS)

# --- Game Variables ---
game_running = False
score = 0
lives = 3

# --- Canvas Setup ---
win.title("Cosmic Drifter")
win.geometry(f"{WIDTH}x{HEIGHT}")
win.resizable(False, False)

canvas = tk.Canvas(win, bg="black", width=WIDTH, height=HEIGHT)
canvas.pack()

# --- Game Objects (Classes for better organization) ---

class GameObject:
    def __init__(self, x, y, radius, color, vx=0, vy=0):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = vx
        self.vy = vy
        self.id = None # Canvas object ID

    def draw(self, canvas):
        if self.id:
            canvas.delete(self.id)
        self.id = canvas.create_oval(self.x - self.radius, self.y - self.radius,
                                     self.x + self.radius, self.y + self.radius,
                                     fill=self.color, outline=self.color)

    def update(self):
        self.x += self.vx
        self.y += self.vy

        # Wrap-around screen
        if self.x < 0: self.x = WIDTH
        if self.x > WIDTH: self.x = 0
        if self.y < 0: self.y = HEIGHT
        if self.y > HEIGHT: self.y = 0
    
    def distance_to(self, other):
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

class Ship(GameObject):
    def __init__(self, x, y, size, color="white"):
        super().__init__(x, y, size / 2, color) # radius is half size
        self.angle = math.pi / 2 # Facing upwards initially
        self.thrusting = False
        self.turning_left = False
        self.turning_right = False
        self.id_body = None
        self.id_flame = None

    def draw(self, canvas):
        if self.id_body:
            canvas.delete(self.id_body)
            canvas.delete(self.id_flame)
        
        # Calculate ship points (nose, back-left, back-right)
        nose_x = self.x + self.radius * math.cos(self.angle)
        nose_y = self.y - self.radius * math.sin(self.angle) # Y-axis inverted in Tkinter

        back_left_x = self.x + self.radius * math.cos(self.angle + 3 * math.pi / 4)
        back_left_y = self.y - self.radius * math.sin(self.angle + 3 * math.pi / 4)

        back_right_x = self.x + self.radius * math.cos(self.angle - 3 * math.pi / 4)
        back_right_y = self.y - self.radius * math.sin(self.angle - 3 * math.pi / 4)

        self.id_body = canvas.create_polygon(nose_x, nose_y, 
                                             back_left_x, back_left_y, 
                                             back_right_x, back_right_y, 
                                             fill=self.color, outline="grey")
        
        # Draw thrust flame if thrusting
        if self.thrusting:
            flame_length = self.radius * 0.8
            flame_width = self.radius * 0.6
            
            # Back center of the ship
            back_cx = self.x + self.radius * math.cos(self.angle - math.pi)
            back_cy = self.y - self.radius * math.sin(self.angle - math.pi)

            # Flame tip (behind the ship)
            flame_tip_x = back_cx + flame_length * math.cos(self.angle - math.pi)
            flame_tip_y = back_cy - flame_length * math.sin(self.angle - math.pi)

            # Flame base points (wider at the back)
            flame_base_left_x = back_cx + flame_width/2 * math.cos(self.angle + math.pi/2)
            flame_base_left_y = back_cy - flame_width/2 * math.sin(self.angle + math.pi/2)

            flame_base_right_x = back_cx + flame_width/2 * math.cos(self.angle - math.pi/2)
            flame_base_right_y = back_cy - flame_width/2 * math.sin(self.angle - math.pi/2)

            self.id_flame = canvas.create_polygon(flame_tip_x, flame_tip_y,
                                                  flame_base_left_x, flame_base_left_y,
                                                  flame_base_right_x, flame_base_right_y,
                                                  fill="orange", outline="red")

    def update(self):
        # Rotate
        if self.turning_left:
            self.angle += SHIP_ROTATION_SPEED
        if self.turning_right:
            self.angle -= SHIP_ROTATION_SPEED
        
        # Thrust
        if self.thrusting:
            self.vx += SHIP_THRUST * math.cos(self.angle)
            self.vy -= SHIP_THRUST * math.sin(self.angle) # Y-axis inverted

        # Apply drag
        self.vx *= SHIP_DRAG
        self.vy *= SHIP_DRAG

        super().update() # Update position and wrap-around

class BlackHole(GameObject):
    def __init__(self, x, y):
        super().__init__(x, y, BLACK_HOLE_RADIUS, "black")
        self.gravity_radius = BLACK_HOLE_GRAVITY_RADIUS
        self.id_gravity_field = None
    
    def draw(self, canvas):
        # Draw the black hole itself
        super().draw(canvas)
        # Draw a subtle gravitational field indicator
        if self.id_gravity_field:
            canvas.delete(self.id_gravity_field)
        self.id_gravity_field = canvas.create_oval(self.x - self.gravity_radius, self.y - self.gravity_radius,
                                                   self.x + self.gravity_radius, self.y + self.gravity_radius,
                                                   outline="darkblue", dash=(2,2)) # Dotted line for gravity field

    def apply_gravity(self, ship):
        dist = self.distance_to(ship)
        if dist > self.radius and dist < self.gravity_radius:
            # Calculate direction vector from ship to black hole
            dx = self.x - ship.x
            dy = self.y - ship.y
            
            # Normalize and apply pull
            force_magnitude = BLACK_HOLE_GRAVITY_PULL / (dist / 50) # Stronger closer
            ship.vx += force_magnitude * (dx / dist)
            ship.vy += force_magnitude * (dy / dist)

class Star:
    def __init__(self, x, y, size=1):
        self.x = x
        self.y = y
        self.size = size
        self.id = None
        self.color = random.choice(["white", "lightgray", "silver"])
    
    def draw(self, canvas):
        if self.id: # Stars are drawn once and kept, so only delete if re-drawing
            canvas.delete(self.id)
        self.id = canvas.create_oval(self.x - self.size/2, self.y - self.size/2,
                                     self.x + self.size/2, self.y + self.size/2,
                                     fill=self.color, outline=self.color)

# --- Global Game Objects ---
player_ship = None
target_planet = None
asteroids = []
black_holes = []
stars = []

# --- UI Elements ---
score_label = tk.Label(win, text=f"Score: {score}", font=("Consolas", 20), fg="white", bg="black")
score_label.place(x=10, y=10)

lives_label = tk.Label(win, text=f"Lives: {lives}", font=("Consolas", 20), fg="white", bg="black")
lives_label.place(x=WIDTH - 150, y=10)

game_over_label = tk.Label(win, text="GAME OVER", font=("Consolas", 48, "bold"), fg="red", bg="black")
game_over_label.place(relx=0.5, rely=0.4, anchor="center")
game_over_label.lower() # Hide initially

restart_button = tk.Button(win, text="Restart", font=("Consolas", 24), command=lambda: reset_game(True))
restart_button.place(relx=0.5, rely=0.6, anchor="center")
restart_button.lower() # Hide initially

# --- Game Functions ---

def generate_stars():
    global stars
    # Clear previous stars if any
    for star in stars:
        if star.id: canvas.delete(star.id)
    stars = []
    for _ in range(STAR_COUNT):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        stars.append(Star(x, y, random.randint(1, 2)))

def generate_new_level():
    global target_planet, asteroids, black_holes

    # Clear previous objects
    if target_planet and target_planet.id: canvas.delete(target_planet.id)
    for obj_list in [asteroids, black_holes]:
        for obj in obj_list:
            if obj.id: canvas.delete(obj.id)
            if isinstance(obj, BlackHole) and obj.id_gravity_field: 
                canvas.delete(obj.id_gravity_field)
    
    asteroids = []
    black_holes = []

    # Player ship reset position (for new level or respawn)
    player_ship.x = WIDTH / 2
    player_ship.y = HEIGHT / 2
    player_ship.vx = 0
    player_ship.vy = 0
    player_ship.angle = math.pi / 2
    player_ship.thrusting = False
    player_ship.turning_left = False
    player_ship.turning_right = False


    # Generate target planet
    target_planet = GameObject(random.randint(PLANET_SIZE, WIDTH - PLANET_SIZE),
                               random.randint(PLANET_SIZE, HEIGHT - PLANET_SIZE),
                               PLANET_SIZE / 2, "lightblue")
    
    # Ensure planet isn't too close to ship start
    while player_ship.distance_to(target_planet) < (WIDTH / 4):
         target_planet = GameObject(random.randint(PLANET_SIZE, WIDTH - PLANET_SIZE),
                               random.randint(PLANET_SIZE, HEIGHT - PLANET_SIZE),
                               PLANET_SIZE / 2, "lightblue")


    # Generate asteroids
    for _ in range(ASTEROID_COUNT):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        radius = random.randint(ASTEROID_MIN_SIZE, ASTEROID_MAX_SIZE) / 2
        vx = random.uniform(-ASTEROID_SPEED, ASTEROID_SPEED)
        vy = random.uniform(-ASTEROID_SPEED, ASTEROID_SPEED)
        asteroid = GameObject(x, y, radius, "gray", vx, vy)
        
        # Check for overlap with ship or planet, regenerate if too close
        safe_distance = max(player_ship.radius + asteroid.radius + 50, target_planet.radius + asteroid.radius + 50)
        while asteroid.distance_to(player_ship) < safe_distance or \
              asteroid.distance_to(target_planet) < safe_distance:
            asteroid.x = random.randint(0, WIDTH)
            asteroid.y = random.randint(0, HEIGHT)
        asteroids.append(asteroid)

    # Generate black holes
    for _ in range(BLACK_HOLE_COUNT):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        black_hole = BlackHole(x, y)
        
        # Check for overlap with ship or planet, regenerate if too close
        safe_distance = max(player_ship.radius + black_hole.radius + 100, target_planet.radius + black_hole.radius + 100)
        while black_hole.distance_to(player_ship) < safe_distance or \
              black_hole.distance_to(target_planet) < safe_distance:
            black_hole.x = random.randint(0, WIDTH)
            black_hole.y = random.randint(0, HEIGHT)
        black_holes.append(black_hole)


def start_game():
    global game_running, score, lives, player_ship
    
    if player_ship is None: # Initialize player ship once
        player_ship = Ship(WIDTH / 2, HEIGHT / 2, SHIP_SIZE)

    score = 0
    lives = 3
    game_running = True
    
    score_label.config(text=f"Score: {score}")
    lives_label.config(text=f"Lives: {lives}")
    game_over_label.lower()
    restart_button.lower()

    generate_stars()
    generate_new_level()
    update_game()

def reset_game(from_button=False):
    global game_running, score, lives
    
    if not from_button: # Called when starting for the first time
        start_game()
        return

    # Clear all existing drawings
    canvas.delete("all")
    
    # Re-initialize game state
    game_running = False # Will be set to true by start_game()
    score = 0
    lives = 3

    start_game() # This will generate new level, update labels, and start update_game loop

def game_over():
    global game_running
    game_running = False
    game_over_label.lift()
    restart_button.lift()
    # Clear ship flame if it was on
    if player_ship.id_flame:
        canvas.delete(player_ship.id_flame)
        player_ship.id_flame = None

def update_game():
    if not game_running:
        return

    canvas.delete("all") # Clear canvas for redraw

    # Draw stars first
    for star in stars:
        star.draw(canvas)

    # Apply black hole gravity
    for bh in black_holes:
        bh.apply_gravity(player_ship)

    # Update and draw player ship
    player_ship.update()
    player_ship.draw(canvas)

    # Update and draw target planet
    target_planet.draw(canvas)

    # Update and draw hazards
    for asteroid in asteroids:
        asteroid.update()
        asteroid.draw(canvas)
    
    for bh in black_holes:
        # Black holes don't move in this implementation, just draw
        bh.draw(canvas)

    # Collision detection
    # Ship vs Planet
    if player_ship.distance_to(target_planet) < (player_ship.radius + target_planet.radius):
        global score
        score += 100
        score_label.config(text=f"Score: {score}")
        generate_new_level() # Next level!

    # Ship vs Asteroids
    for asteroid in asteroids:
        if player_ship.distance_to(asteroid) < (player_ship.radius + asteroid.radius):
            global lives
            lives -= 1
            lives_label.config(text=f"Lives: {lives}")
            
            if lives <= 0:
                game_over()
                return
            else:
                # Reset ship position after hit
                player_ship.x = WIDTH / 2
                player_ship.y = HEIGHT / 2
                player_ship.vx = 0
                player_ship.vy = 0
                player_ship.angle = math.pi / 2
                player_ship.thrusting = False
                player_ship.turning_left = False
                player_ship.turning_right = False
                # Briefly hide the ship to simulate respawn visual
                canvas.delete(player_ship.id_body)
                canvas.delete(player_ship.id_flame)
                
    # Ship vs Black Holes (immediate collision if within main radius)
    for bh in black_holes:
        if player_ship.distance_to(bh) < (player_ship.radius + bh.radius):
            lives -= 1
            lives_label.config(text=f"Lives: {lives}")

            if lives <= 0:
                game_over()
                return
            else:
                # Reset ship position after hit
                player_ship.x = WIDTH / 2
                player_ship.y = HEIGHT / 2
                player_ship.vx = 0
                player_ship.vy = 0
                player_ship.angle = math.pi / 2
                player_ship.thrusting = False
                player_ship.turning_left = False
                player_ship.turning_right = False
                canvas.delete(player_ship.id_body)
                canvas.delete(player_ship.id_flame)

    win.after(GAME_SPEED, update_game)

# --- Event Handlers ---
def key_press(event):
    if not game_running:
        return
    if event.keysym in ("Up", "w", "W"):
        player_ship.thrusting = True
    elif event.keysym in ("Left", "a", "A"):
        player_ship.turning_left = True
    elif event.keysym in ("Right", "d", "D"):
        player_ship.turning_right = True

def key_release(event):
    if not game_running:
        return
    if event.keysym in ("Up", "w", "W"):
        player_ship.thrusting = False
    elif event.keysym in ("Left", "a", "A"):
        player_ship.turning_left = False
    elif event.keysym in ("Right", "d", "D"):
        player_ship.turning_right = False

win.bind("<KeyPress>", key_press)
win.bind("<KeyRelease>", key_release)

# --- Initial Game Start ---
win.after(100, reset_game) # Call reset_game after a short delay to allow Tkinter to set up

win.mainloop()