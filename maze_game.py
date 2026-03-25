"""
Maze Game - Easy / Hard / Extreme modes with pygame.
Uses a virtual environment (venv): create with `python -m venv venv` then activate and `pip install -r requirements.txt`.
"""
import pygame
import random
from collections import deque

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TITLE = "Maze Game"
WIDTH, HEIGHT = 800, 600
CELL_SIZE = 32
HUD_HEIGHT = 72
GRID_W = (WIDTH - 80) // CELL_SIZE
GRID_H = (HEIGHT - HUD_HEIGHT - 40) // CELL_SIZE
FPS = 60
BUTTON_RADIUS = 10
PANEL_RADIUS = 12

# UI theme - clean, modern
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BG_DARK = (18, 22, 30)
BG_PANEL = (28, 34, 48)
WALL_COLOR = (45, 52, 68)
PATH_COLOR = (235, 238, 245)
EXIT_COLOR = (56, 193, 114)
EXIT_GLOW = (80, 220, 140)
PLAYER_COLOR = (66, 133, 244)
PLAYER_GLOW = (100, 160, 255)
ENEMY_COLOR = (234, 67, 53)
ENEMY_GLOW = (255, 100, 80)
ACCENT = (66, 133, 244)
ACCENT_HOVER = (100, 160, 255)
TEXT_PRIMARY = (245, 248, 255)
TEXT_SECONDARY = (160, 170, 190)
TEXT_MUTED = (100, 112, 132)
BUTTON_BG = (38, 46, 62)
BUTTON_HOVER = (55, 68, 92)
BUTTON_BORDER = (66, 133, 244)
LIVES_COLOR = (255, 190, 90)
SUCCESS_COLOR = (56, 193, 114)
MENU_BG = BG_DARK
MENU_ITEM = TEXT_SECONDARY
MENU_HOVER = ACCENT_HOVER
TEXT_TITLE = TEXT_PRIMARY
STATS_COLOR = (180, 210, 255)

# Modes
MODE_EASY = "easy"
MODE_HARD = "hard"
MODE_EXTREME = "extreme"

# States
STATE_MAIN_MENU = "main_menu"
STATE_PLAYING = "playing"
STATE_LEVEL_TRANSITION = "level_transition"
STATE_LEVEL_COMPLETE = "level_complete"
STATE_GAME_COMPLETE = "game_complete"
STATE_DEAD = "dead"
STATE_EXIT = "exit"

# Transition display duration (seconds)
TRANSITION_DURATION = 1.8

# Chase distance (grid steps)
CHASE_DISTANCE = 3

# ---------------------------------------------------------------------------
# Maze generation (simple recursive backtracker)
# ---------------------------------------------------------------------------
def generate_maze(w, h):
    """Generate a maze grid. 0 = wall, 1 = path."""
    grid = [[0] * w for _ in range(h)]
    def carve(y, x):
        grid[y][x] = 1
        dirs = [(0, -2), (0, 2), (-2, 0), (2, 0)]
        random.shuffle(dirs)
        for dy, dx in dirs:
            ny, nx = y + dy, x + dx
            if 0 < ny < h - 1 and 0 < nx < w - 1 and grid[ny][nx] == 0:
                grid[ny][nx] = 1
                grid[y + dy // 2][x + dx // 2] = 1
                carve(ny, nx)
    carve(1, 1)
    return grid

def get_level_maze(level_index):
    """Return maze dimensions and seed for level (1-5). Slightly larger per level."""
    random.seed(42 + level_index)
    w = min(GRID_W, 12 + level_index * 2)
    h = min(GRID_H, 10 + level_index * 2)
    return generate_maze(w, h)

def find_empty_cell(maze, exclude=None):
    exclude = exclude or []
    cells = []
    for y in range(len(maze)):
        for x in range(len(maze[0])):
            if maze[y][x] == 1 and (x, y) not in exclude:
                cells.append((x, y))
    return random.choice(cells) if cells else (1, 1)

# ---------------------------------------------------------------------------
# Pathfinding (BFS for enemy chase)
# ---------------------------------------------------------------------------
def manhattan(ax, ay, bx, by):
    return abs(ax - bx) + abs(ay - by)

def neighbors(maze, x, y):
    w, h = len(maze[0]), len(maze)
    out = []
    for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h and maze[ny][nx] == 1:
            out.append((nx, ny))
    return out

def bfs_path(maze, start, goal):
    """Return a path from start to goal (list of (x,y)) or empty list."""
    sx, sy = start
    gx, gy = goal
    if (sx, sy) == (gx, gy):
        return [(sx, sy)]
    queue = deque([(sx, sy)])
    came = {(sx, sy): None}
    while queue:
        x, y = queue.popleft()
        for nx, ny in neighbors(maze, x, y):
            if (nx, ny) not in came:
                came[(nx, ny)] = (x, y)
                if (nx, ny) == (gx, gy):
                    path = []
                    cur = (gx, gy)
                    while cur is not None:
                        path.append(cur)
                        cur = came[cur]
                    path.reverse()
                    return path
                queue.append((nx, ny))
    return []

# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------
class Enemy:
    def __init__(self, x, y, speed=1, smarter=False):
        self.x = x
        self.y = y
        self.speed = speed  # moves per N frames
        self.smarter = smarter
        self.path = []
        self.patrol_target = None
        self.frame_count = 0

    def grid_pos(self):
        return (self.x, self.y)

    def update(self, maze, player_pos, chase_distance):
        px, py = player_pos
        dist = manhattan(self.x, self.y, px, py)
        self.frame_count += 1
        if self.frame_count < self.speed:
            return
        self.frame_count = 0

        if dist <= chase_distance:
            # Chase: use pathfinding toward player
            path = bfs_path(maze, (self.x, self.y), (px, py))
            if len(path) >= 2:
                self.x, self.y = path[1][0], path[1][1]
        else:
            # Patrol: random adjacent move
            adj = neighbors(maze, self.x, self.y)
            if adj:
                if self.smarter and random.random() < 0.7 and self.patrol_target:
                    path = bfs_path(maze, (self.x, self.y), self.patrol_target)
                    if len(path) >= 2:
                        self.x, self.y = path[1][0], path[1][1]
                        return
                self.patrol_target = random.choice(adj)
                self.x, self.y = self.patrol_target

def draw_rounded_rect(surface, color, rect, radius=0, border=0, border_color=None):
    """Draw a rounded rectangle. border_radius supported in pygame 2.0+."""
    if radius <= 0:
        pygame.draw.rect(surface, color, rect)
        if border > 0 and border_color:
            pygame.draw.rect(surface, border_color, rect, border)
        return
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border > 0 and border_color:
        pygame.draw.rect(surface, border_color, rect, border, border_radius=radius)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
        self.clock = pygame.time.Clock()
        try:
            self.font_title = pygame.font.SysFont("Segoe UI", 48, bold=True)
            self.font_large = pygame.font.SysFont("Segoe UI", 32)
            self.font_medium = pygame.font.SysFont("Segoe UI", 24)
            self.font_small = pygame.font.SysFont("Segoe UI", 18)
        except Exception:
            self.font_title = pygame.font.Font(None, 56)
            self.font_large = pygame.font.Font(None, 40)
            self.font_medium = pygame.font.Font(None, 28)
            self.font_small = pygame.font.Font(None, 22)

        self.state = STATE_MAIN_MENU
        self.mode = None
        self.lives = 3
        self.level = 1
        self.unlocked_hard = False
        self.unlocked_extreme = False
        self.total_deaths = 0
        self.total_time_seconds = 0.0
        self.level_start_time = 0.0
        self.maze = None
        self.player_x = self.player_y = 0
        self.exit_x = self.exit_y = 0
        self.enemies = []
        self.maze_offset_x = 0
        self.maze_offset_y = 0
        self.menu_selection = 0
        self.play_again_selection = 0
        self.transition_message = ""
        self.transition_start_time = 0.0

    def start_easy(self):
        self.mode = MODE_EASY
        self.lives = 3
        self.level = 1
        self._start_level()

    def start_hard(self):
        self.mode = MODE_HARD
        self.lives = 3
        self.level = 1
        self._start_level()

    def start_extreme(self):
        self.mode = MODE_EXTREME
        self.lives = 5
        self.level = 1
        self._start_level()

    def _start_level(self):
        self.maze = get_level_maze(self.level)
        self.enemies = []
        h, w = len(self.maze), len(self.maze[0])
        self.player_x, self.player_y = find_empty_cell(self.maze)
        self.exit_x, self.exit_y = find_empty_cell(self.maze, [(self.player_x, self.player_y)])
        if self.mode in (MODE_HARD, MODE_EXTREME):
            for _ in range(min(self.level + 1, 4)):
                ex, ey = find_empty_cell(self.maze, [(self.player_x, self.player_y), (self.exit_x, self.exit_y)])
                speed = 8 if self.mode == MODE_EXTREME else 12
                self.enemies.append(Enemy(ex, ey, speed=speed, smarter=(self.mode == MODE_EXTREME)))
        self.maze_offset_x = (WIDTH - w * CELL_SIZE) // 2
        self.maze_offset_y = HUD_HEIGHT + max(0, (HEIGHT - HUD_HEIGHT - h * CELL_SIZE) // 2)
        self.state = STATE_PLAYING
        self.level_start_time = pygame.time.get_ticks() / 1000.0

    def respawn_player(self):
        self.player_x, self.player_y = find_empty_cell(
            self.maze, [(self.exit_x, self.exit_y)] + [e.grid_pos() for e in self.enemies]
        )

    def check_caught(self):
        for e in self.enemies:
            if (self.player_x, self.player_y) == e.grid_pos():
                return True
        return False

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            if self.state == STATE_PLAYING:
                self.total_time_seconds += dt

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.state = STATE_EXIT
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self.state == STATE_MAIN_MENU:
                        if event.key == pygame.K_UP:
                            self.menu_selection = (self.menu_selection - 1) % 4
                        elif event.key == pygame.K_DOWN:
                            self.menu_selection = (self.menu_selection + 1) % 4
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if self.menu_selection == 0:
                                self.start_easy()
                            elif self.menu_selection == 1 and self.unlocked_hard:
                                self.start_hard()
                            elif self.menu_selection == 2 and self.unlocked_extreme:
                                self.start_extreme()
                            elif self.menu_selection == 3:
                                self.state = STATE_EXIT
                                running = False
                    elif self.state == STATE_PLAYING:
                        moved = False
                        if event.key == pygame.K_UP:
                            if self._can_move(self.player_x, self.player_y - 1):
                                self.player_y -= 1
                                moved = True
                        elif event.key == pygame.K_DOWN:
                            if self._can_move(self.player_x, self.player_y + 1):
                                self.player_y += 1
                                moved = True
                        elif event.key == pygame.K_LEFT:
                            if self._can_move(self.player_x - 1, self.player_y):
                                self.player_x -= 1
                                moved = True
                        elif event.key == pygame.K_RIGHT:
                            if self._can_move(self.player_x + 1, self.player_y):
                                self.player_x += 1
                                moved = True
                    elif self.state == STATE_GAME_COMPLETE:
                        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            if self.play_again_selection == 0:
                                self.state = STATE_MAIN_MENU
                                self.play_again_selection = 0
                            else:
                                self.state = STATE_EXIT
                                running = False
                        elif event.key == pygame.K_UP:
                            self.play_again_selection = 0
                        elif event.key == pygame.K_DOWN:
                            self.play_again_selection = 1

            if self.state == STATE_PLAYING:
                # Update enemies (Hard / Extreme only)
                for e in self.enemies:
                    e.update(self.maze, (self.player_x, self.player_y), CHASE_DISTANCE)
                if self.check_caught():
                    self.lives -= 1
                    self.total_deaths += 1
                    if self.lives <= 0:
                        # Reset to Level 1 of current difficulty; lives reset to 3 (or 5 in Extreme)
                        max_lives = 5 if self.mode == MODE_EXTREME else 3
                        self.lives = max_lives
                        self.level = 1
                        self.state = STATE_LEVEL_TRANSITION
                        self.transition_message = "Game Over — Back to Level 1"
                        self.transition_start_time = pygame.time.get_ticks() / 1000.0
                    else:
                        self.respawn_player()
                elif (self.player_x, self.player_y) == (self.exit_x, self.exit_y):
                    if self.level < 5:
                        self.level += 1
                        self.state = STATE_LEVEL_TRANSITION
                        self.transition_message = f"Level {self.level}"
                        self.transition_start_time = pygame.time.get_ticks() / 1000.0
                    else:
                        if self.mode == MODE_EASY:
                            self.unlocked_hard = True
                            self.lives = 3
                            self.state = STATE_MAIN_MENU
                        elif self.mode == MODE_HARD:
                            self.unlocked_extreme = True
                            self.lives = 3
                            self.state = STATE_MAIN_MENU
                        else:
                            self.state = STATE_GAME_COMPLETE

            if self.state == STATE_LEVEL_TRANSITION:
                elapsed = pygame.time.get_ticks() / 1000.0 - self.transition_start_time
                if elapsed >= TRANSITION_DURATION:
                    self._start_level()

            self.draw()
            pygame.display.flip()

        pygame.quit()

    def _can_move(self, x, y):
        h, w = len(self.maze), len(self.maze[0])
        if 0 <= x < w and 0 <= y < h:
            return self.maze[y][x] == 1
        return False

    def draw(self):
        self.screen.fill(MENU_BG)
        if self.state == STATE_MAIN_MENU:
            self._draw_main_menu()
        elif self.state == STATE_PLAYING:
            self._draw_maze()
            self._draw_hud()
        elif self.state == STATE_LEVEL_TRANSITION:
            self._draw_level_transition()
        elif self.state == STATE_GAME_COMPLETE:
            self._draw_game_complete()

    def _draw_main_menu(self):
        # Title
        title = self.font_title.render("MAZE GAME", True, TEXT_PRIMARY)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))
        sub = self.font_small.render("Choose difficulty", True, TEXT_MUTED)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 125))

        btn_w, btn_h = 320, 52
        base_y = 180
        menu_items = [
            ("Easy", "3 lives • No enemies"),
            ("Hard", "3 lives • Enemies chase" if self.unlocked_hard else "Complete Easy to unlock"),
            ("Extreme", "5 lives • Smarter enemies" if self.unlocked_extreme else "Complete Hard to unlock"),
            ("Exit", "Quit game"),
        ]
        unlocked_list = [True, self.unlocked_hard, self.unlocked_extreme, True]
        for i in range(4):
            label, sublabel = menu_items[i]
            unlocked = unlocked_list[i]
            is_hover = i == self.menu_selection
            rx = WIDTH // 2 - btn_w // 2
            ry = base_y + i * (btn_h + 14)
            rect = pygame.Rect(rx, ry, btn_w, btn_h)
            bg = BUTTON_HOVER if (is_hover and unlocked) else BUTTON_BG
            if not unlocked:
                bg = (32, 36, 44)
            draw_rounded_rect(self.screen, bg, rect, radius=BUTTON_RADIUS, border=2 if is_hover and unlocked else 0, border_color=BUTTON_BORDER)
            text_color = TEXT_PRIMARY if (is_hover and unlocked) or unlocked else TEXT_MUTED
            lbl = self.font_medium.render(label, True, text_color)
            self.screen.blit(lbl, (rx + 24, ry + 10))
            sub_surf = self.font_small.render(sublabel, True, TEXT_MUTED if unlocked else (80, 85, 95))
            self.screen.blit(sub_surf, (rx + 24, ry + 34))
        hint = self.font_small.render("↑↓ Navigate   Enter Select", True, TEXT_MUTED)
        self.screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 48))

    def _draw_maze(self):
        h, w = len(self.maze), len(self.maze[0])
        for y in range(h):
            for x in range(w):
                rect = pygame.Rect(self.maze_offset_x + x * CELL_SIZE, self.maze_offset_y + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                if self.maze[y][x] == 1:
                    draw_rounded_rect(self.screen, PATH_COLOR, rect, radius=2)
                    pygame.draw.rect(self.screen, (220, 224, 235), rect, 1)
                else:
                    pygame.draw.rect(self.screen, WALL_COLOR, rect)
                    pygame.draw.rect(self.screen, (35, 42, 55), rect, 1)
        pad = 5
        exit_rect = pygame.Rect(
            self.maze_offset_x + self.exit_x * CELL_SIZE + pad,
            self.maze_offset_y + self.exit_y * CELL_SIZE + pad,
            CELL_SIZE - pad * 2, CELL_SIZE - pad * 2
        )
        draw_rounded_rect(self.screen, EXIT_GLOW, exit_rect, radius=6)
        draw_rounded_rect(self.screen, EXIT_COLOR, exit_rect, radius=6, border=2, border_color=(255, 255, 255))
        player_rect = pygame.Rect(
            self.maze_offset_x + self.player_x * CELL_SIZE + pad,
            self.maze_offset_y + self.player_y * CELL_SIZE + pad,
            CELL_SIZE - pad * 2, CELL_SIZE - pad * 2
        )
        draw_rounded_rect(self.screen, PLAYER_COLOR, player_rect, radius=6, border=2, border_color=PLAYER_GLOW)
        for e in self.enemies:
            er = pygame.Rect(
                self.maze_offset_x + e.x * CELL_SIZE + pad,
                self.maze_offset_y + e.y * CELL_SIZE + pad,
                CELL_SIZE - pad * 2, CELL_SIZE - pad * 2
            )
            draw_rounded_rect(self.screen, ENEMY_COLOR, er, radius=6)

    def _draw_hud(self):
        bar = pygame.Rect(0, 0, WIDTH, HUD_HEIGHT)
        pygame.draw.rect(self.screen, BG_PANEL, bar)
        pygame.draw.line(self.screen, (40, 48, 64), (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT), 2)
        # Lives
        lives_label = self.font_small.render("LIVES", True, TEXT_MUTED)
        self.screen.blit(lives_label, (24, 14))
        lives_val = self.font_large.render(str(self.lives), True, LIVES_COLOR)
        self.screen.blit(lives_val, (24, 34))
        # Difficulty
        mode_display = self.mode.capitalize()
        mode_rect = pygame.Rect(WIDTH // 2 - 90, 16, 180, 40)
        draw_rounded_rect(self.screen, BUTTON_BG, mode_rect, radius=8)
        mode_text = self.font_medium.render(mode_display, True, TEXT_PRIMARY)
        self.screen.blit(mode_text, (mode_rect.centerx - mode_text.get_width() // 2, mode_rect.centery - mode_text.get_height() // 2))
        # Level (right of center)
        level_label = self.font_small.render("LEVEL", True, TEXT_MUTED)
        lx = WIDTH // 2 + 110
        self.screen.blit(level_label, (lx, 14))
        level_val = self.font_large.render(f"{self.level} / 5", True, ACCENT)
        self.screen.blit(level_val, (lx, 34))
        # Time
        time_label = self.font_small.render("TIME", True, TEXT_MUTED)
        self.screen.blit(time_label, (WIDTH - 88, 14))
        time_val = self.font_medium.render(f"{int(self.total_time_seconds)}s", True, STATS_COLOR)
        self.screen.blit(time_val, (WIDTH - 88, 34))
        # Hint
        hint = self.font_small.render("Arrow keys — move", True, TEXT_MUTED)
        self.screen.blit(hint, (WIDTH - 140, HEIGHT - 28))

    def _draw_level_transition(self):
        # Dim overlay
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(BG_DARK)
        self.screen.blit(overlay, (0, 0))
        # Message panel
        panel = pygame.Rect(WIDTH // 2 - 220, HEIGHT // 2 - 70, 440, 140)
        draw_rounded_rect(self.screen, BG_PANEL, panel, radius=PANEL_RADIUS, border=2, border_color=ACCENT)
        msg = self.font_large.render(self.transition_message, True, TEXT_PRIMARY)
        self.screen.blit(msg, (panel.centerx - msg.get_width() // 2, panel.centery - msg.get_height() // 2 - 10))
        sub_text = "Lives reset — try again" if "Game Over" in self.transition_message else "Get ready..."
        sub = self.font_small.render(sub_text, True, TEXT_MUTED)
        self.screen.blit(sub, (panel.centerx - sub.get_width() // 2, panel.centery + 20))

    def _draw_game_complete(self):
        title = self.font_title.render("Congratulations!", True, SUCCESS_COLOR)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 90))
        sub = self.font_small.render("You completed all modes", True, TEXT_MUTED)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 150))
        # Stats panel
        panel = pygame.Rect(WIDTH // 2 - 200, 190, 400, 100)
        draw_rounded_rect(self.screen, BG_PANEL, panel, radius=PANEL_RADIUS)
        total_time = self.font_medium.render(f"Total time: {int(self.total_time_seconds)} sec", True, STATS_COLOR)
        self.screen.blit(total_time, (panel.centerx - total_time.get_width() // 2, panel.y + 28))
        deaths = self.font_medium.render(f"Total deaths: {self.total_deaths}", True, TEXT_SECONDARY)
        self.screen.blit(deaths, (panel.centerx - deaths.get_width() // 2, panel.y + 58))
        # Buttons
        opts = ["Play Again", "Exit"]
        btn_w, btn_h = 240, 48
        base_y = 330
        for i, opt in enumerate(opts):
            is_hover = i == self.play_again_selection
            rx = WIDTH // 2 - btn_w // 2
            ry = base_y + i * (btn_h + 12)
            rect = pygame.Rect(rx, ry, btn_w, btn_h)
            bg = BUTTON_HOVER if is_hover else BUTTON_BG
            draw_rounded_rect(self.screen, bg, rect, radius=BUTTON_RADIUS, border=2 if is_hover else 0, border_color=BUTTON_BORDER)
            surf = self.font_medium.render(opt, True, TEXT_PRIMARY if is_hover else TEXT_SECONDARY)
            self.screen.blit(surf, (rect.centerx - surf.get_width() // 2, rect.centery - surf.get_height() // 2))
        hint = self.font_small.render("↑↓ Navigate   Enter Select", True, TEXT_MUTED)
        self.screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 48))

# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    game = Game()
    game.run()
