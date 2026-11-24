# Colors
# 000000 / (0,     0,   0) (schwarz)
# 55415f / (85,   65,  95) (lila)
# 646964 / (100, 105, 100) (grau)
# d77355 / (215, 115,  85) (rot)
# 508cd7 / (80,  140, 215) (blau)
# 64b964 / (100, 185, 100) (grün)
# e6c86e / (230, 200, 110) (gelb)
# dcf5ff / (220, 245, 255) (weiß)

colors = [
    "#a100f2",
    "#7bdff2",
    "#b58db6",
    "#16db93",
    "#5a83ed",
    "#f1c453",
    "#f29e4c",
    "#fe5f55",
    "#83e377",
    "#fb6376",
    "#0db39e",
    "#495867",
    "#78290f",
]


def hexToRGB(hex_val):
    h = hex_val.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))

class LightFieldColor:
    # Field color (red, green, blue)
    background = (255, 255, 255)
    score_board = (244, 243, 249)
    # grid_background = (241, 241, 241)
    grid = (241, 241, 241)
    hazard = (145, 145, 145, 150)
    font_color = (34, 34, 34)
    food = (255, 92, 117)
    SNAKE_COLORS = [hexToRGB(c) for c in colors]


class DarkFieldColor:
    # Field color (red, green, blue)
    background = (14, 11, 24)
    score_board = (60, 2, 101)
    grid = (57, 57, 57)
    # grid = (214, 213, 234)
    hazard = (128, 128, 140, 150)
    font_color = (231, 239, 239)
    food = (255, 92, 117)
    SNAKE_COLORS = [hexToRGB(c) for c in colors]
