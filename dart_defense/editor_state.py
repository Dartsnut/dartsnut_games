import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Tuple

ToolName = Literal["path", "towers", "enemy_types", "waves"]
Point = Tuple[float, float]

# Grid constants (matching game.py and editor_main.py)
CELL_WIDTH = 32
CELL_HEIGHT = 16
GRID_WIDTH = 4
GRID_HEIGHT = 8


def pixel_to_cell(pixel_x: float, pixel_y: float) -> Tuple[int, int]:
    """Convert pixel coordinates to cell coordinates."""
    col = int(pixel_x // CELL_WIDTH)
    row = int(pixel_y // CELL_HEIGHT)
    return col, row


def cell_to_pixel(col: int, row: int) -> Tuple[float, float]:
    """Convert cell coordinates to pixel coordinates (center of cell)."""
    pixel_x = col * CELL_WIDTH + CELL_WIDTH // 2
    pixel_y = row * CELL_HEIGHT + CELL_HEIGHT // 2
    return float(pixel_x), float(pixel_y)


def _default_level() -> Dict[str, Any]:
    """Return a minimal default level structure compatible with the game."""
    return {
        "window": {"width": 128, "height": 160},
        "path": [[0, 5], [3, 5]],  # Cell coordinates: [[col, row], ...]
        "enemy_types": {
            "basic": {"speed": 25.0, "max_hp": 5},
        },
        "waves": [
            {"enemy_type": "basic", "count": 10, "spawn_interval": 1.0},
        ],
        "tower_spawns": [],
        "upgrade_milestones": [],
    }


@dataclass
class EditorHistoryEntry:
    level: Dict[str, Any]


@dataclass
class EditorState:
    """In‑memory representation of the level being edited."""

    level_name: str
    level: Dict[str, Any]
    tool: ToolName = "path"
    modified: bool = False
    selected_index: Optional[int] = None
    hover_index: Optional[int] = None
    history: List[EditorHistoryEntry] = field(default_factory=list)
    future: List[EditorHistoryEntry] = field(default_factory=list)

    @property
    def window_size(self) -> Tuple[int, int]:
        win = self.level.get("window") or {}
        return int(win.get("width", 128)), int(win.get("height", 160))

    @property
    def path(self) -> List[Point]:
        """Return path as pixel coordinates for rendering (converted from cell coordinates)."""
        cell_path = self.level.get("path", [])
        return [cell_to_pixel(int(col), int(row)) for col, row in cell_path]

    @path.setter
    def path(self, pts: List[Point]) -> None:
        """Set path from pixel coordinates (converted to cell coordinates)."""
        self._snapshot()
        # Convert pixel coordinates to cell coordinates
        cell_path = [pixel_to_cell(x, y) for x, y in pts]
        self.level["path"] = [[int(col), int(row)] for col, row in cell_path]
        self.modified = True

    @property
    def tower_spawns(self) -> List[Dict[str, Any]]:
        return list(self.level.get("tower_spawns", []))

    @tower_spawns.setter
    def tower_spawns(self, spawns: List[Dict[str, Any]]) -> None:
        self._snapshot()
        self.level["tower_spawns"] = spawns
        self.modified = True

    # --- Enemy types and waves helpers -----------------------------------------

    def get_enemy_types(self) -> List[Tuple[str, Dict[str, Any]]]:
        enemy_types = self.level.get("enemy_types") or {}
        # Preserve insertion order from the dict.
        return list(enemy_types.items())

    def set_enemy_types(self, items: List[Tuple[str, Dict[str, Any]]]) -> None:
        self._snapshot()
        self.level["enemy_types"] = {name: spec for name, spec in items}
        self.modified = True

    def get_waves(self) -> List[Dict[str, Any]]:
        return list(self.level.get("waves", []))

    def set_waves(self, waves: List[Dict[str, Any]]) -> None:
        self._snapshot()
        self.level["waves"] = waves
        self.modified = True

    def _snapshot(self) -> None:
        # Lightweight undo: store whole level dict copies.
        self.history.append(
            EditorHistoryEntry(level=json.loads(json.dumps(self.level)))
        )
        self.future.clear()

    def undo(self) -> None:
        if not self.history:
            return
        entry = self.history.pop()
        self.future.append(EditorHistoryEntry(level=self.level))
        self.level = json.loads(json.dumps(entry.level))
        self.modified = True

    def redo(self) -> None:
        if not self.future:
            return
        entry = self.future.pop()
        self.history.append(EditorHistoryEntry(level=self.level))
        self.level = json.loads(json.dumps(entry.level))
        self.modified = True


def load_level_for_edit(base_dir: str, name: str) -> EditorState:
    levels_dir = os.path.join(base_dir, "levels")
    os.makedirs(levels_dir, exist_ok=True)
    path = os.path.join(levels_dir, f"{name}.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = _default_level()
    return EditorState(level_name=name, level=data)


def save_level(base_dir: str, state: EditorState) -> None:
    levels_dir = os.path.join(base_dir, "levels")
    os.makedirs(levels_dir, exist_ok=True)
    path = os.path.join(levels_dir, f"{state.level_name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state.level, f, ensure_ascii=False, indent=2)
    state.modified = False


__all__ = [
    "EditorState",
    "ToolName",
    "load_level_for_edit",
    "save_level",
    "CELL_WIDTH",
    "CELL_HEIGHT",
    "GRID_WIDTH",
    "GRID_HEIGHT",
    "pixel_to_cell",
    "cell_to_pixel",
]
