"""
Player view: what a single snake sees under incomplete information.

Target location in the repo: environment/Battlesnake/helper/player_view.py

The filtering mirrors the environment's export logic:
  * BoardState.export_json  -> food, hazards, lasers and snakes are filtered
  * Snake.export_json       -> own body and health are fully visible; other snakes
                               only inside the view kernel, hidden runs of segments
                               collapse into one gap (the environment's (-1, -1) dummy)
  * Laser.export_json       -> only cells inside the kernel; shooter, origin and
                               direction only if the shooter's head is inside the kernel

Use it on the FULL environment board (e.g. env.board) for visualisation/debugging.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple

from PIL import Image, ImageDraw, ImageFont

from environment.Battlesnake.model.Position import Position
from environment.Battlesnake.model.Snake import Snake
from environment.Battlesnake.model.board_state import BoardState
from environment.renderer.field_color import LightFieldColor as FieldColor, hexToRGB

Cell = Tuple[int, int]

DIM_FACTOR = 0.35                 # brightness of cells outside the view
LASER_COLOR = (255, 215, 0)
FRESH_FOOD_COLOR = (255, 255, 255)


# ----------------------------------------------------------------- helpers

def _rgb(color) -> Tuple[int, int, int]:
    if isinstance(color, str):
        return hexToRGB(color)
    return tuple(color)[:3]


def _font(size: int):
    font_file = Path(__file__).parent.parent / "fonts" / "karla" / "Karla-Regular.ttf"
    try:
        return ImageFont.truetype(str(font_file), size)
    except OSError:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1


# ------------------------------------------------------------- view kernel

def view_kernel(center: Position, radius: int, width: int, height: int, shape: str = "square") -> Set[Cell]:
    """
    Cells visible from `center`. radius < 0 means unlimited view (whole board).

    shape "square":  max(|dx|, |dy|) <= radius
    shape "diamond": |dx| + |dy| <= radius

    The Exporter's kernel is not part of the files I was given. Check which shape
    it uses and set `shape` accordingly.
    """
    if radius < 0:
        return {(x, y) for x in range(width) for y in range(height)}

    kernel: Set[Cell] = set()
    for x in range(max(0, center.x - radius), min(width, center.x + radius + 1)):
        for y in range(max(0, center.y - radius), min(height, center.y + radius + 1)):
            dx, dy = abs(x - center.x), abs(y - center.y)
            inside = (max(dx, dy) <= radius) if shape == "square" else (dx + dy <= radius)
            if inside:
                kernel.add((x, y))
    return kernel


# ------------------------------------------------------------- data model

@dataclass
class SnakeView:
    snake_id: str
    name: str
    is_you: bool
    body: List[Optional[Cell]]     # None = hidden run of segments (gap)
    health: Optional[int]          # only known for your own snake

    @property
    def head(self) -> Optional[Cell]:
        return self.body[0] if self.body else None


@dataclass
class LaserView:
    cells: List[Cell]                  # only cells inside the view
    origin: Optional[Cell] = None      # shooter head, only if visible
    shooter_id: Optional[str] = None   # only if shooter head is visible
    direction: Optional[str] = None    # only if shooter head is visible


@dataclass
class PlayerView:
    turn: int
    width: int
    height: int
    kernel: Set[Cell]
    snakes: List[SnakeView]
    food: List[Cell]
    fresh_food: Set[Cell]              # spawned this turn -> visible to everyone
    hazards: List[Cell]
    lasers: List[LaserView]


# ----------------------------------------------------------------- builder

def _visible_body(body: List[Position], kernel: Set[Cell]) -> List[Optional[Cell]]:
    """
    Same rule as Snake.export_json. Visible segments are kept. A run of hidden
    segments becomes a single None. Dummy segments (-1, -1), as they appear in
    agent-side boards, count as hidden.
    """
    visible_body: List[Optional[Cell]] = []
    prev_visible = True
    for i, part in enumerate(body):
        cell = (part.x, part.y)
        visible = part.x >= 0 and part.y >= 0 and cell in kernel
        if visible:
            visible_body.append(cell)
        elif i == 0 or prev_visible:
            visible_body.append(None)
        prev_visible = visible
    return visible_body


def build_player_view(board: BoardState, you: Snake, view_radius: int, shape: str = "square") -> PlayerView:
    kernel = view_kernel(you.get_head(), view_radius, board.width, board.height, shape)

    snakes: List[SnakeView] = []
    for s in board.snakes:
        if s.snake_id == you.snake_id:
            # own snake is fully visible, including health
            snakes.append(SnakeView(
                snake_id=s.snake_id, name=s.snake_name or "?", is_you=True,
                body=[(p.x, p.y) for p in s.body], health=s.health,
            ))
        else:
            snakes.append(SnakeView(
                snake_id=s.snake_id, name=s.snake_name or "?", is_you=False,
                body=_visible_body(s.body, kernel), health=None,
            ))

    food: List[Cell] = []
    fresh_food: Set[Cell] = set()
    for f in board.food:
        cell = (f.x, f.y)
        fresh_now = f.spawn_turn is not None and f.spawn_turn == board.turn
        if cell in kernel or f.spawn_turn is None or fresh_now:
            food.append(cell)
            if fresh_now:
                fresh_food.add(cell)

    hazards = [(h.x, h.y) for h in board.hazards if (h.x, h.y) in kernel]

    lasers: List[LaserView] = []
    for laser in board.lasers:
        cells = [(c.x, c.y) for c in laser.cells if (c.x, c.y) in kernel]
        origin_visible = laser.origin is not None and (laser.origin.x, laser.origin.y) in kernel
        if not origin_visible and not cells:
            # fired outside the view, e.g. a laser at the wall: the observer sees nothing
            continue
        lasers.append(LaserView(
            cells=cells,
            origin=(laser.origin.x, laser.origin.y) if origin_visible else None,
            shooter_id=laser.snake_id if origin_visible else None,
            direction=(laser.direction.value if origin_visible and laser.direction else None),
        ))

    return PlayerView(
        turn=board.turn, width=board.width, height=board.height, kernel=kernel,
        snakes=snakes, food=food, fresh_food=fresh_food, hazards=hazards, lasers=lasers,
    )


# --------------------------------------------------------------- renderer

def render_player_view(view: PlayerView, pixel_per_field: int = 40) -> Image.Image:
    """
    Dimmed cells are outside the view. Gaps (hidden body parts) are not drawn,
    because their positions are unknown to the observer. The footer lists them.
    """
    ppf = pixel_per_field
    font = _font(int(ppf * 0.6))

    you_health = next((s.health for s in view.snakes if s.is_you), None)
    footer = [f"Turn {view.turn}  |  your health: {you_health}"]
    for s in view.snakes:
        if not s.is_you:
            head = "head visible" if s.head is not None else "head hidden"
            shown = sum(1 for c in s.body if c is not None)
            footer.append(f"{s.name}: {head}, {shown} segment(s) visible")
    footer.append(f"lasers visible this turn: {len(view.lasers)}")

    line_h = int(ppf * 0.6) + 8
    board_h = view.height * ppf
    bg = _rgb(FieldColor.background)
    text_color = tuple(255 - c for c in bg)
    dim = tuple(int(c * DIM_FACTOR) for c in bg)

    img = Image.new("RGB", (view.width * ppf, board_h + line_h * len(footer)), bg)
    draw = ImageDraw.Draw(img)

    def box(cell: Cell):
        x, y = cell
        left, top = x * ppf, (view.height - 1 - y) * ppf   # (0, 0) bottom-left, like the env renderer
        return left, top, left + ppf - 1, top + ppf - 1

    def center(b):
        return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2

    for x in range(view.width):
        for y in range(view.height):
            draw.rectangle(box((x, y)), fill=bg if (x, y) in view.kernel else dim)

    for cell in view.hazards:
        draw.rectangle(box(cell), fill=_rgb(FieldColor.hazard))

    palette = [_rgb(c) for c in FieldColor.SNAKE_COLORS]
    for i, s in enumerate(view.snakes):
        color = palette[i % len(palette)]
        for cell in s.body:
            if cell is not None:
                draw.rectangle(box(cell), fill=color)
        if s.head is not None:
            draw.text(center(box(s.head)), "H", fill=(0, 0, 0), anchor="mm", font=font)

    for laser in view.lasers:
        for cell in laser.cells:
            draw.rectangle(box(cell), outline=LASER_COLOR, width=3)

    for cell in view.food:
        draw.text(center(box(cell)), "O", fill=_rgb(FieldColor.food), anchor="mm", font=font)
        if cell in view.fresh_food:
            draw.rectangle(box(cell), outline=FRESH_FOOD_COLOR, width=2)

    for i, line in enumerate(footer):
        draw.text((6, board_h + i * line_h + 4), line, fill=text_color, font=font)

    return img
