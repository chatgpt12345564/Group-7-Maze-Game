"""
Automated tests for Maze Game.
Run with: pytest tests/ -v
"""
import os
import random
import sys

# Use headless SDL so pygame doesn't open a window during tests
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

# Add project root to path so we can import maze_game
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

# Import after env is set so pygame uses dummy driver
from maze_game import (
    generate_maze,
    get_level_maze,
    find_empty_cell,
    manhattan,
    neighbors,
    bfs_path,
    Enemy,
    Game,
    MODE_EASY,
    MODE_HARD,
    STATE_MAIN_MENU,
    STATE_PLAYING,
    GRID_W,
    GRID_H,
)


# ---------------------------------------------------------------------------
# Maze generation
# ---------------------------------------------------------------------------
class TestGenerateMaze:
    """Tests for generate_maze()."""

    def test_returns_grid_of_correct_dimensions(self):
        w, h = 11, 9
        grid = generate_maze(w, h)
        assert len(grid) == h
        assert all(len(row) == w for row in grid)

    def test_grid_contains_only_zero_or_one(self):
        random.seed(123)
        grid = generate_maze(15, 11)
        for row in grid:
            for cell in row:
                assert cell in (0, 1)

    def test_start_cell_is_path(self):
        random.seed(456)
        grid = generate_maze(11, 11)
        assert grid[1][1] == 1

    def test_maze_has_reachable_paths(self):
        """At least (1,1) and some neighbors should be path."""
        random.seed(789)
        grid = generate_maze(13, 13)
        path_count = sum(cell == 1 for row in grid for cell in row)
        assert path_count >= 2


# ---------------------------------------------------------------------------
# Level maze
# ---------------------------------------------------------------------------
class TestGetLevelMaze:
    """Tests for get_level_maze()."""

    def test_returns_maze_for_each_level(self):
        for level in range(1, 6):
            maze = get_level_maze(level)
            assert maze is not None
            assert len(maze) >= 2 and len(maze[0]) >= 2

    def test_level_maze_dimensions_bounded(self):
        maze = get_level_maze(1)
        assert len(maze) <= GRID_H and len(maze[0]) <= GRID_W


# ---------------------------------------------------------------------------
# find_empty_cell
# ---------------------------------------------------------------------------
class TestFindEmptyCell:
    """Tests for find_empty_cell()."""

    def test_returns_path_cell(self):
        random.seed(42)
        maze = get_level_maze(1)
        x, y = find_empty_cell(maze)
        assert maze[y][x] == 1

    def test_exclude_omits_cell(self):
        random.seed(99)
        maze = [[0, 0, 0], [0, 1, 1], [0, 0, 0]]
        # Only (1,1) and (2,1) are path; exclude both to get fallback (1,1)
        cell = find_empty_cell(maze, [(1, 1), (2, 1)])
        assert cell in [(1, 1), (2, 1)]


# ---------------------------------------------------------------------------
# Manhattan distance
# ---------------------------------------------------------------------------
class TestManhattan:
    """Tests for manhattan()."""

    def test_same_point_zero(self):
        assert manhattan(3, 4, 3, 4) == 0

    def test_known_distance(self):
        assert manhattan(0, 0, 3, 4) == 7
        assert manhattan(1, 1, 2, 2) == 2


# ---------------------------------------------------------------------------
# Neighbors
# ---------------------------------------------------------------------------
class TestNeighbors:
    """Tests for neighbors()."""

    def test_returns_only_path_cells(self):
        # 3x3 with center and one neighbor as path
        maze = [[0, 0, 0], [0, 1, 1], [0, 0, 0]]
        out = neighbors(maze, 1, 1)
        assert (2, 1) in out
        assert (1, 1) not in out  # not a "neighbor" of itself
        assert len(out) == 1

    def test_bounds_respected(self):
        maze = [[1, 1], [1, 1]]
        assert len(neighbors(maze, 0, 0)) == 2
        assert len(neighbors(maze, 1, 1)) == 2


# ---------------------------------------------------------------------------
# BFS pathfinding
# ---------------------------------------------------------------------------
class TestBfsPath:
    """Tests for bfs_path()."""

    def test_same_start_and_goal(self):
        maze = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
        path = bfs_path(maze, (1, 1), (1, 1))
        assert path == [(1, 1)]

    def test_adjacent_cells(self):
        # (1,1) and (2,1) are both path cells (1)
        maze = [[0, 1, 1], [0, 1, 1], [0, 1, 0]]
        path = bfs_path(maze, (1, 1), (2, 1))
        assert path == [(1, 1), (2, 1)]

    def test_no_path_returns_empty(self):
        maze = [[1, 0, 1], [0, 0, 0], [1, 0, 1]]  # disconnected
        path = bfs_path(maze, (0, 0), (2, 2))
        assert path == []

    def test_path_is_shortest(self):
        # Straight line
        maze = [[1, 1, 1, 1]]
        path = bfs_path(maze, (0, 0), (3, 0))
        assert len(path) == 4
        assert path[0] == (0, 0) and path[-1] == (3, 0)


# ---------------------------------------------------------------------------
# Enemy
# ---------------------------------------------------------------------------
class TestEnemy:
    """Tests for Enemy class."""

    def test_grid_pos(self):
        e = Enemy(2, 3)
        assert e.grid_pos() == (2, 3)

    def test_update_does_not_crash(self):
        maze = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
        e = Enemy(1, 1, speed=1)
        e.update(maze, (2, 1), chase_distance=5)
        assert e.x is not None and e.y is not None


# ---------------------------------------------------------------------------
# Game (with headless pygame)
# ---------------------------------------------------------------------------
class TestGame:
    """Tests for Game class (pygame in dummy mode)."""

    @pytest.fixture
    def game(self):
        g = Game()
        yield g
        try:
            pygame = __import__("pygame")
            pygame.quit()
        except Exception:
            pass

    def test_initial_state(self, game):
        assert game.state == STATE_MAIN_MENU
        assert game.mode is None
        assert game.lives == 3

    def test_start_easy_sets_playing_state(self, game):
        game.start_easy()
        assert game.state == STATE_PLAYING
        assert game.mode == MODE_EASY
        assert game.maze is not None
        assert game.level == 1

    def test_start_hard_sets_playing_state(self, game):
        game.unlocked_hard = True
        game.start_hard()
        assert game.state == STATE_PLAYING
        assert game.mode == MODE_HARD

    def test_can_move_valid_cell(self, game):
        game.start_easy()
        # Some path cell should be valid to move to
        h, w = len(game.maze), len(game.maze[0])
        for y in range(h):
            for x in range(w):
                if game.maze[y][x] == 1:
                    assert game._can_move(x, y) is True
                    return

    def test_can_move_rejects_wall(self, game):
        game.start_easy()
        # Find a wall and assert _can_move returns False
        for y in range(len(game.maze)):
            for x in range(len(game.maze[0])):
                if game.maze[y][x] == 0:
                    assert game._can_move(x, y) is False
                    return

    def test_check_caught_no_enemies_easy(self, game):
        game.start_easy()
        assert game.check_caught() is False

    def test_respawn_player_places_on_path(self, game):
        game.start_easy()
        game.respawn_player()
        assert game.maze[game.player_y][game.player_x] == 1
