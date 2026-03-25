# Maze Game

A pygame maze game with **Easy**, **Hard**, and **Extreme** modes. Use a **venv** (virtual environment) to run it.

## Setup with venv

1. **Create a virtual environment** (one-time):
   ```bash
   python -m venv venv
   ```

2. **Activate the venv**:
   - Windows (PowerShell): `.\venv\Scripts\Activate.ps1`
   - Windows (CMD): `venv\Scripts\activate.bat`
   - macOS/Linux: `source venv/bin/activate`

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the game**:
   ```bash
   python maze_game.py
   ```

## How to play

- **Main menu**: Use **UP/DOWN** to choose **Start Game (Easy / Hard / Extreme)** or **Exit**. Press **ENTER** to confirm.
- **Easy**: 3 lives, 5 levels, no enemies. Reach the green exit to advance.
- **Hard**: Unlocked after Easy. 3 lives, 5 levels, enemies patrol and chase when you’re within 3 steps.
- **Extreme**: Unlocked after Hard. 5 lives, 5 levels, faster and smarter enemies.
- **Controls**: **Arrow keys** to move. Reach the **green** tile to finish the level.
- **Lives**: If an enemy catches you, you lose a life and respawn. At 0 lives, the level restarts and lives reset (3 or 5 depending on mode).
- **Game complete**: After finishing Extreme mode 5, you see total time, total deaths, **Play Again** (main menu), or **Exit**.
