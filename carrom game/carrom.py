import pygame
import math
import os
import random

# ---------------- SETTINGS ----------------
WIDTH, HEIGHT = 800, 800
FPS = 60
FRICTION = 0.985
WALL_BOUNCE = 0.7
POCKET_RADIUS = 45
MARGIN = 65 
USER_BASELINE_Y = HEIGHT - 165
BOT_BASELINE_Y = 165

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Carrom Pro: User vs Robot")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 22, bold=True)

# ---------------- LOAD ASSETS ----------------
BASE_PATH = os.path.dirname(__file__)

def load_img(name, size):
    path = os.path.join(BASE_PATH, name)
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.smoothscale(img, (size, size))
    except:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (200, 0, 0), (size//2, size//2), size//2)
        return surf

img_white = load_img("white.png", 38)
img_black = load_img("black.png", 38)
img_queen = load_img("queen.png", 38)
img_striker = load_img("striker.png", 55)
img_board = load_img("board.png", 800)

# ---------------- PIECE CLASS ----------------
class Piece:
    def __init__(self, x, y, radius, ptype, image):
        self.x, self.y = x, y
        self.vx, self.vy = 0, 0
        self.radius = radius
        self.type = ptype
        self.image = image
        self.active = True

    def move(self):
        if not self.active: return
        self.x += self.vx
        self.y += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION

        if math.hypot(self.vx, self.vy) < 0.15:
            self.vx = self.vy = 0

        # Wall Collisions
        if self.x - self.radius < MARGIN:
            self.x = MARGIN + self.radius
            self.vx *= -WALL_BOUNCE
        elif self.x + self.radius > WIDTH - MARGIN:
            self.x = WIDTH - MARGIN - self.radius
            self.vx *= -WALL_BOUNCE
            
        if self.y - self.radius < MARGIN:
            self.y = MARGIN + self.radius
            self.vy *= -WALL_BOUNCE
        elif self.y + self.radius > HEIGHT - MARGIN:
            self.y = HEIGHT - MARGIN - self.radius
            self.vy *= -WALL_BOUNCE

    def draw(self):
        if self.active:
            rect = self.image.get_rect(center=(int(self.x), int(self.y)))
            screen.blit(self.image, rect)

# ---------------- PHYSICS ----------------
def resolve_collision(a, b):
    dx, dy = a.x - b.x, a.y - b.y
    dist = math.hypot(dx, dy)
    if dist < a.radius + b.radius and dist > 0:
        overlap = (a.radius + b.radius) - dist
        nx, ny = dx / dist, dy / dist
        a.x += nx * overlap / 2
        a.y += ny * overlap / 2
        b.x -= nx * overlap / 2
        b.y -= ny * overlap / 2

        dvx, dvy = a.vx - b.vx, a.vy - b.vy
        vel_normal = dvx * nx + dvy * ny
        if vel_normal > 0: return

        a.vx -= vel_normal * nx
        a.vy -= vel_normal * ny
        b.vx += vel_normal * nx
        b.vy += vel_normal * ny

# ---------------- GAME ENGINE ----------------
class CarromGame:
    def __init__(self):
        self.pieces = []
        self.striker = None
        self.turn = "USER" # "USER" or "BOT"
        self.state = "SLIDING" # SLIDING, PULLING, MOVING
        self.slider_x = WIDTH // 2
        self.setup_board()

    def setup_board(self):
        cx, cy = WIDTH // 2, HEIGHT // 2
        self.pieces = [Piece(cx, cy, 19, "queen", img_queen)]
        for i in range(6):
            angle = math.radians(i * 60)
            img = img_white if i % 2 == 0 else img_black
            self.pieces.append(Piece(cx + 42 * math.cos(angle), cy + 42 * math.sin(angle), 19, "coin", img))
        self.striker = Piece(WIDTH//2, USER_BASELINE_Y, 27, "striker", img_striker)

    def check_pockets(self):
        pockets = [(85, 85), (WIDTH-85, 85), (85, HEIGHT-85), (WIDTH-85, HEIGHT-85)]
        for p in self.pieces + [self.striker]:
            if not p.active: continue
            for px, py in pockets:
                if math.hypot(p.x - px, p.y - py) < POCKET_RADIUS:
                    p.active = False
                    p.vx = p.vy = 0

    def bot_logic(self):
        # AI selects a piece and shoots toward it
        targets = [p for p in self.pieces if p.active]
        if targets:
            target = random.choice(targets)
            self.striker.x = random.randint(200, 600)
            self.striker.y = BOT_BASELINE_Y
            dx = target.x - self.striker.x
            dy = target.y - self.striker.y
            dist = math.hypot(dx, dy)
            self.striker.vx = (dx / dist) * 18
            self.striker.vy = (dy / dist) * 18
            self.state = "MOVING"

    def update(self):
        if self.state == "MOVING":
            active_pieces = [p for p in self.pieces if p.active] + [self.striker]
            for p in active_pieces: p.move()
            for i in range(len(active_pieces)):
                for j in range(i + 1, len(active_pieces)):
                    resolve_collision(active_pieces[i], active_pieces[j])
            self.check_pockets()

            if all(p.vx == 0 and p.vy == 0 for p in active_pieces):
                self.turn = "BOT" if self.turn == "USER" else "USER"
                self.state = "SLIDING"
                self.striker.active = True
                self.striker.y = USER_BASELINE_Y if self.turn == "USER" else BOT_BASELINE_Y
                self.striker.x = WIDTH // 2
                self.slider_x = WIDTH // 2

# ---------------- MAIN ----------------
game = CarromGame()
pull_start = None

while True:
    screen.blit(img_board, (0, 0))
    mouse_pos = pygame.mouse.get_pos()
    
    # Draw Slider UI (Bottom bar from image)
    slider_rect = pygame.Rect(200, 730, 400, 30)
    pygame.draw.rect(screen, (50, 100, 100), slider_rect, border_radius=15)
    pygame.draw.circle(screen, (200, 150, 50), (int(game.slider_x), 745), 20) # Slider Handle

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); exit()

        if game.turn == "USER" and game.state == "SLIDING":
            # Slide logic
            if pygame.mouse.get_pressed()[0]:
                if slider_rect.collidepoint(mouse_pos):
                    game.slider_x = mouse_pos[0]
                    game.striker.x = game.slider_x
                
            if event.type == pygame.MOUSEBUTTONDOWN:
                if math.hypot(mouse_pos[0]-game.striker.x, mouse_pos[1]-game.striker.y) < game.striker.radius:
                    game.state = "PULLING"
                    pull_start = mouse_pos

        elif game.state == "PULLING":
            if event.type == pygame.MOUSEBUTTONUP:
                dx = pull_start[0] - mouse_pos[0]
                dy = pull_start[1] - mouse_pos[1]
                game.striker.vx = dx * 0.2
                game.striker.vy = dy * 0.2
                game.state = "MOVING"

    # Robot Turn
    if game.turn == "BOT" and game.state == "SLIDING":
        pygame.time.delay(500)
        game.bot_logic()

    game.update()

    # Draw Pieces
    for p in game.pieces: p.draw()
    game.striker.draw()

    # Draw Aim line for User
    if game.state == "PULLING":
        pygame.draw.line(screen, (255, 255, 255), (game.striker.x, game.striker.y), mouse_pos, 2)

    # Info UI
    msg = f"Turn: {game.turn} | {'Slide Bar to move' if game.state == 'SLIDING' else 'Release to Shoot'}"
    info = font.render(msg, True, (255, 255, 255))
    screen.blit(info, (20, 20))

    pygame.display.flip()
    clock.tick(FPS)