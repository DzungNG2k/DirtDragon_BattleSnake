import sys
from typing import Tuple
import os

import numpy as np
import pygame

from .field_color import LightFieldColor, DarkFieldColor
from .icon_getter import get_head_from_assets, get_tail_from_assets
from .helper.rounded_rect import AAfilledRoundedRect

from environment.Battlesnake.helper.DirectionUtil import DirectionUtil
from environment.Battlesnake.model.Direction import Direction
from environment.Battlesnake.model.board_state import BoardState
from environment.Battlesnake.model.EliminationEvent import EliminatedCause
from environment.Battlesnake.model.Snake import Snake

pygame.init()
pygame.font.init()

LEADERBOARD_WIDTH = 400
LEADERBOARD_ITEM_HEIGHT = 80
LEADERBOARD_ITEM_PADDING = 20
GAME_PADDING = 30
GRID_WIDTH = 3
BORDER_RADIUS = 15


class GameRenderer:
    """
    Diese Klasse sorgt dafür, dass das Spiel mittels pygame angezeigt werden kann.
    """

    def __init__(
        self,
        max_game_width: int,
        max_game_height: int,
        max_num_snakes: int,
        game_mode: str,
        dark_mode=False,
        view_radius: int = -1,
        render_dead_snakes: bool = True,
    ):
        """
        Erstellt ein Fenster für das Spiel
        :param game_width: Spielfeldbreite
        :param game_height: Spielfeldhöhe
        :param nb_snakes: Anzahl der Schlangen im Leaderboard
        """

        self.pixel_per_field = 30
        self.y_inverted = True
        self.max_game_width = max_game_width
        self.max_game_height = max_game_height
        self.draw_winner_overlay = False

        self.surface_game = None
        self.surface_leaderboard = None
        self.game_pixel_width = 0
        self.game_pixel_height = 0
        self.leaderboard_pixel_height = 0
        self.screen = None
        self.grid_rects = None

        self.game_mode = game_mode.capitalize()
        self.view_radius = view_radius
        self.color_palette = None
        self.dark_mode = dark_mode
        self.render_dead_snakes = render_dead_snakes
        
        self.update_dark_mode()

        self.setup(
            game_width=max_game_width,
            game_height=max_game_height,
            nb_snakes=max_num_snakes,
        )
        self.init_screen()

        self.health_bar_rects = None

        try:
            # karla_path_bold = os.path.join(os.path.dirname(os.path.abspath(__file__)),
            #                            "./fonts/karla/Karla-Bold.ttf")
            poppins_path_bold = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "./fonts/Poppins/Poppins-Bold.ttf",
            )
            poppins_path_regular = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "./fonts/Poppins/Poppins-Regular.ttf",
            )
            poppins_path_light = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "./fonts/Poppins/Poppins-Light.ttf",
            )
            self.myfont_name = pygame.font.Font(poppins_path_bold, 25)
            self.myfont_die_reason = pygame.font.Font(poppins_path_regular, 16)
            self.myfont_latency = pygame.font.Font(poppins_path_light, 16)
        except FileNotFoundError:
            print("WARNING: Fonts not found! Using system default", file=sys.stderr)
            self.myfont_name = pygame.font.Font(pygame.font.get_default_font(), 25)
            self.myfont_die_reason = pygame.font.Font(
                pygame.font.get_default_font(), 16
            )
            self.myfont_latency = pygame.font.Font(pygame.font.get_default_font(), 16)

    def init_screen(self):
        total_width = (
            GAME_PADDING
            + self.game_pixel_width
            + GAME_PADDING
            + LEADERBOARD_WIDTH
            + GAME_PADDING
            + LEADERBOARD_ITEM_PADDING
        )
        total_height = (
            GAME_PADDING
            + max(self.game_pixel_height, self.leaderboard_pixel_height)
            + GAME_PADDING
        )

        self.screen = pygame.display.set_mode((total_width, total_height))

        pygame.display.set_caption("KI-Labor Battlesnake")

    def setup(self, game_width: int, game_height: int, nb_snakes):
        game_pixel_width = game_width * self.pixel_per_field
        game_pixel_height = game_height * self.pixel_per_field

        leaderboard_pixel_height = (
            nb_snakes * LEADERBOARD_ITEM_HEIGHT
            + (nb_snakes + 1) * LEADERBOARD_ITEM_PADDING
        )

        self.surface_game = pygame.Surface(
            (
                game_pixel_width,
                game_pixel_height,
            )
        )
        self.surface_leaderboard = pygame.Surface(
            (LEADERBOARD_WIDTH + LEADERBOARD_ITEM_PADDING, leaderboard_pixel_height)
        )

        self.game_height = game_height
        self.game_width = game_width

        self.game_pixel_width = game_pixel_width
        self.game_pixel_height = game_pixel_height
        self.leaderboard_pixel_height = leaderboard_pixel_height

        self.grid_rects = []
        block_size = self.game_to_pixel_scale(np.array([1, 1]))[0]
        for y in range(0, self.game_height):
            for x in range(0, self.game_width):
                self.grid_rects.append(
                    (
                        pygame.Rect(
                            x * block_size, y * block_size, block_size, block_size
                        ),
                        (x, (self.game_height - y - 1) if self.y_inverted else y),
                    )
                )

    def update_dark_mode(self):

        if self.dark_mode:
            self.color_palette = DarkFieldColor
        else:
            self.color_palette = LightFieldColor

    def display(self, board: BoardState):
        """
        Zeigt das Spiel an
        :param board: Game Objekt, das angezeigt wird
        :return:
        """

        assert self.screen
        assert self.surface_game
        assert self.surface_leaderboard
        assert self.color_palette

        # Der Hintergrund wird mit Hintergrundfarbe gefüllt
        self.screen.fill(self.color_palette.background)

        # Die Spieloberfläche wird gezeichnet
        self.render(board, self.surface_game)
        self.render_leaderboard(board, self.surface_leaderboard)

        game_position = (GAME_PADDING, GAME_PADDING)
        self.screen.blit(self.surface_game, game_position)

        # Das Leaderboard wird gezeichnet
        leaderboard_y_start = GAME_PADDING + max(
            (self.game_pixel_height - self.leaderboard_pixel_height) / 2, 0
        )
        leaderboard_position = (
            GAME_PADDING + self.game_pixel_width + GAME_PADDING,
            leaderboard_y_start,
        )
        self.screen.blit(self.surface_leaderboard, leaderboard_position)

        # Wenn das Spiel gewonnen wurde, Info anzeigen
        if board.finished() and self.draw_winner_overlay:
            if len(board.snakes) == 1:
                snake = board.snakes[0]
                snake_name = snake.snake_name or "Unbekannte Snake"
                message = snake_name + " hat gewonnen"
            else:
                message = "Unentschieden"

            font = pygame.font.Font(None, 40)
            text = font.render(message, True, (255, 255, 255))

            text_rect = text.get_rect()
            text_x = self.screen.get_width() / 2 - text_rect.width / 2
            text_y = self.screen.get_height() / 2 - text_rect.height / 2
            self.screen.blit(text, [text_x, text_y])

        # draw turn
        turn = self.myfont_name.render(
            f"TURN   {board.turn}", True, self.color_palette.font_color
        )
        self.screen.blit(
            turn,
            (
                leaderboard_position[0]
                + self.surface_leaderboard.get_size()[0] // 2
                - 2 * 25,
                leaderboard_y_start - 25,
            ),
        )

        # draw gamemode
        rules = self.myfont_latency.render(
            f"Rules: {self.game_mode}", True, self.color_palette.font_color
        )
        self.screen.blit(
            rules,
            (
                leaderboard_position[0]
                + self.surface_leaderboard.get_size()[0] // 2
                - 2 * 25,
                leaderboard_y_start + self.surface_leaderboard.get_size()[1],
            ),
        )

        # GUI aktualisieren
        pygame.display.flip()

    def game_to_pixel_coordinates(self, pts: np.ndarray):
        """
        Umrechnung der Spielfeldkoordinaten in Pixelkoordinaten
        """

        if self.y_inverted:
            pts[..., 1] = self.game_height - pts[..., 1]

        return (pts * self.pixel_per_field).astype(np.int32)

    def game_to_pixel_scale(self, data: np.ndarray):
        return data * self.pixel_per_field

    @staticmethod
    def color_image(image: pygame.Surface, color: Tuple[int, int, int]):
        arr = pygame.surfarray.pixels3d(image)
        
        # select foreground pixels (black)
        m = arr[:, :, :3] == 0
        m = np.all(m, axis=2)
        arr[m, 0] = color[0]
        arr[m, 1] = color[1]
        arr[m, 2] = color[2]

    @staticmethod
    def rotate_points_around_center(pts: np.ndarray, cnt: np.ndarray, degrees: float):
        """
        Rotiert die Punkte pts um das Zentrum cnt um die angegebene Gradzahl
        :param pts: Punkte, die rotiert werden sollen
        :param cnt: Zentrum der Rotation
        :param degrees: Grad um die rotiert werden soll
        :return: rotierte Punkte
        """
        ang = degrees / 180 * np.pi
        return (
            np.dot(
                pts - cnt,
                np.array([[np.cos(ang), np.sin(ang)], [-np.sin(ang), np.cos(ang)]]),
            )
            + cnt
        )

    @staticmethod
    def flip_points_around_center(
        pts: np.ndarray, cnt: np.ndarray, vertical=False, horizontal=False
    ):
        flip_mult = np.eye(2, 2)

        if vertical:
            flip_mult[0, 0] = -1

        if horizontal:
            flip_mult[1, 1] = -1

        return np.dot(pts - cnt, flip_mult) + cnt

    @staticmethod
    def rotate_asset(image: pygame.Surface, direction: Direction, y_inverted: bool):
        """
        Rotates Battlesnake head/tail asset toward given direction.
        Default is Direction.Right
        https://stackoverflow.com/questions/4183208/how-do-i-rotate-an-image-around-its-center-using-pygame
        """
        loc = image.get_rect().center
        angle = 0
        if direction == Direction.RIGHT:
            return image
        elif direction == Direction.DOWN:
            angle = -90 if y_inverted else 90
        elif direction == Direction.UP:
            angle = 90 if y_inverted else -90
        elif direction == Direction.LEFT:
            return pygame.transform.flip(image, True, False)
        else:
            print("ERROR unknown head direction")
        rot_sprite = pygame.transform.rotate(image, angle)
        rot_sprite.get_rect().center = loc
        return rot_sprite

    @staticmethod
    def rotate_points(
        direction: Direction, pts: np.ndarray, center: np.ndarray, y_inverted
    ):
        """
        Rotiert Punkte um eine Richtung
        Grundausrichtung ist  Direction.RIGHT
        """

        if direction == Direction.DOWN:
            a = 90 if y_inverted else -90
            pts = GameRenderer.rotate_points_around_center(pts, center, a)
            return pts

        elif direction == Direction.RIGHT:
            return GameRenderer.flip_points_around_center(
                pts, center, horizontal=y_inverted
            )

        elif direction == Direction.UP:
            a = -90 if y_inverted else 90
            pts = GameRenderer.rotate_points_around_center(pts, center, a)
            return pts

        elif direction == Direction.LEFT:
            return GameRenderer.flip_points_around_center(
                pts, center, vertical=True, horizontal=y_inverted
            )

        else:
            print("ERROR unknown head direction")

    def render(self, board: BoardState, surface: pygame.Surface):

        assert self.color_palette

        surface.fill(self.color_palette.background)
        # add some rounded edges
        # pygame.draw.rect(
        #     surface,
        #     self.field_color.grid,
        #     (0, 0, *surface.get_size()),
        #     # border_radius=BORDER_RADIUS,
        # )

        snakes = board.get_all_snakes_sorted()


        if self.view_radius != -1:
            grid_viewable_by_snake = []
            for y in range(self.game_height):
                grid_viewable_by_snake.append([])
                for x in range(self.game_width):
                    grid_viewable_by_snake[y].append([])

            # laser mode: the cells hit by lasers are revealed to all snakes
            revealed_by_laser = {(c.x, c.y) for laser in board.lasers for c in laser.cells}

            for y in range(self.game_height):
                y = ((self.game_height - y - 1) if self.y_inverted else y)
                for x in range(self.game_width):
                    for snake_idx, snake in enumerate(snakes):
                        if not snake.is_alive():
                            continue

                        # compute manhattan distance to other snake's head
                        manhattan_distance = abs(x - snake.body[0].x) + abs(y - snake.body[0].y)
                        if manhattan_distance <= self.view_radius or (x, y) in revealed_by_laser:
                            grid_viewable_by_snake[y][x].append(snake_idx)

        else:
            grid_viewable_by_snake = None
                


        # draw grid
        for i, (grid_rect, (x, y)) in enumerate(self.grid_rects):

            if grid_viewable_by_snake is not None:
                snake_colors = []

                for snake_id in grid_viewable_by_snake[y][x]:
                    snake_colors.append(snakes[snake_id].snake_color)
                
                if len(snake_colors) > 0:
                    mix_multiple_color = GameRenderer.mix_multiple_color(snake_colors)

                    default_grid_color = GameRenderer.mix_colors(
                        self.color_palette.grid, LightFieldColor.grid, 0.2
                    )
                    grid_color = GameRenderer.mix_colors(
                        default_grid_color, mix_multiple_color, 0.8
                    )

                else:
                    grid_color = GameRenderer.mix_colors(
                        self.color_palette.grid, DarkFieldColor.grid, 0.2
                    )
            else:
                grid_color = self.color_palette.grid

            pygame.draw.rect(surface, grid_color, grid_rect, 0)  # GRID_WIDTH * 2 - 1
            pygame.draw.rect(surface, self.color_palette.background, grid_rect, 2)  # GRID_WIDTH * 2 - 1

        # draw alive snakes on top of dead snakes

        # Snakes zeichnen
        for snake_idx, snake in enumerate(snakes):
            snake_id = snake.snake_id
            snake_body = snake.body
            snake_length = len(snake_body)
            snake_color = snake.snake_color
            is_alive = snake.is_alive()

            if not self.render_dead_snakes and not is_alive:
                continue
                
            directions = []

            for i in range(snake_length - 1):
                body_cur = snake_body[i]
                body_last = snake_body[i + 1]
                d = DirectionUtil.direction_to_reach_field(
                    from_position=body_last, to_position=body_cur
                )

                # body may have overlapping parts in the beginning
                if d is None:
                    snake_length = i + 1
                    break

                directions.append(d)

            if len(directions) == 0:
                directions.append(Direction.UP)

            # copy last direction for tail
            directions.append(directions[len(directions) - 1])

            for body_idx in range(snake_length):
                body_part = snake_body[body_idx]
                direction = directions[body_idx]

                x_min, y_min, x_max, y_max = (
                    body_part.x,
                    body_part.y,
                    body_part.x + 1,
                    body_part.y + 1,
                )

                if not is_alive:
                    snake_color = GameRenderer.mix_colors(
                        snake.snake_color, self.color_palette.background, 0.2
                    )
                elif self.view_radius != -1:
                    # check if field is in view radius of any other snake
                    in_view_radius = False

                    if grid_viewable_by_snake is None:
                        in_view_radius = True
                    elif len(board.snakes) == 1 and board.snakes[0] == snake:
                        in_view_radius = True
                    elif not board.is_out_of_bounds(body_part) and snake.is_alive():
                        for other_snake_idx in grid_viewable_by_snake[body_part.y][body_part.x]:
                            if other_snake_idx == snake_idx:
                                continue
                            else:
                                in_view_radius = True
                                break

                    if in_view_radius:
                        snake_color = snake.snake_color
                    else:
                        snake_color = GameRenderer.mix_colors(
                            snake.snake_color, DarkFieldColor.background, 0.6
                        )

                # TODO draw a little bit darker if on a hazard
                if body_idx == 0:
                    # Kopf zeichnen

                    head_png = get_head_from_assets(snake.snake_head_icon)
                    scale = tuple(
                        xy - GRID_WIDTH * 2
                        for xy in self.game_to_pixel_scale(np.array((1, 1)))
                    )
                    head_png = pygame.transform.smoothscale(head_png, scale)
                    head_png = GameRenderer.rotate_asset(
                        head_png, direction, self.y_inverted
                    )
                    GameRenderer.color_image(head_png, snake_color)
                    head_rect = head_png.get_rect()
                    head_rect.center = self.game_to_pixel_coordinates(
                        np.array((x_min + 0.5, y_min + 0.5))
                    )
                    surface.blit(head_png, head_rect)

                    # Draw small connector pieces over the grid
                    snake_direction = DirectionUtil.direction_to_reach_field(
                        from_position=snake_body[body_idx + 1], to_position=body_part
                    )
                    snake_direction = (
                        snake_direction if snake_direction is not None else Direction.UP
                    )
                    p_x_min = head_rect.centerx - scale[0] // 2
                    p_x_max = head_rect.centerx + scale[0] // 2
                    p_y_min = head_rect.centery - scale[0] // 2
                    p_y_max = head_rect.centery + scale[0] // 2
                    if snake_direction == Direction.RIGHT:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min - GRID_WIDTH,
                                p_y_min,
                                GRID_WIDTH,
                                p_y_max - p_y_min,
                            ),
                            0,
                        )
                    if snake_direction == Direction.LEFT:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_max, p_y_min, GRID_WIDTH, p_y_max - p_y_min
                            ),
                            0,
                        )
                    if snake_direction == Direction.DOWN:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min,
                                p_y_min - GRID_WIDTH,
                                p_x_max - p_x_min,
                                GRID_WIDTH,
                            ),
                            0,
                        )
                    if snake_direction == Direction.UP:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_max, p_x_max - p_x_min, GRID_WIDTH
                            ),
                            0,
                        )

                elif body_idx == snake_length - 1:
                    # Hinterteil zeichnen

                    tail_png = get_tail_from_assets(snake.snake_tail_icon)
                    scale = tuple(
                        xy - GRID_WIDTH * 2
                        for xy in self.game_to_pixel_scale(np.array((1, 1)))
                    )
                    tail_png = pygame.transform.smoothscale(tail_png, scale)
                    tail_png = GameRenderer.rotate_asset(
                        tail_png, direction.opposite_direction, self.y_inverted
                    )
                    GameRenderer.color_image(tail_png, snake_color)
                    tail_rect = tail_png.get_rect()
                    tail_rect.center = self.game_to_pixel_coordinates(
                        np.array((x_min + 0.5, y_min + 0.5))
                    )
                    surface.blit(tail_png, tail_rect)

                    # Draw small connector pieces over the grid
                    snake_direction = DirectionUtil.direction_to_reach_field(
                        from_position=body_part, to_position=snake_body[body_idx - 1]
                    )
                    snake_direction = (
                        snake_direction if snake_direction is not None else Direction.UP
                    )
                    p_x_min = tail_rect.centerx - scale[0] // 2
                    p_x_max = tail_rect.centerx + scale[0] // 2
                    p_y_min = tail_rect.centery - scale[0] // 2
                    p_y_max = tail_rect.centery + scale[0] // 2
                    if snake_direction == Direction.LEFT:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min - GRID_WIDTH,
                                p_y_min,
                                GRID_WIDTH,
                                p_y_max - p_y_min,
                            ),
                            0,
                        )
                    if snake_direction == Direction.RIGHT:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_max, p_y_min, GRID_WIDTH, p_y_max - p_y_min
                            ),
                            0,
                        )
                    if snake_direction == Direction.UP:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min,
                                p_y_min - GRID_WIDTH,
                                p_x_max - p_x_min,
                                GRID_WIDTH,
                            ),
                            0,
                        )
                    if snake_direction == Direction.DOWN:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_max, p_x_max - p_x_min, GRID_WIDTH
                            ),
                            0,
                        )
                else:
                    pts = [[x_min, y_min], [x_max, y_max]]
                    pts = np.array(pts)
                    pts_pg = self.game_to_pixel_coordinates(pts)

                    p_x_min = min(pts_pg[:, 0]) + GRID_WIDTH
                    p_x_max = max(pts_pg[:, 0]) - GRID_WIDTH
                    p_y_min = min(pts_pg[:, 1]) + GRID_WIDTH
                    p_y_max = max(pts_pg[:, 1]) - GRID_WIDTH

                    x_offsets = (
                        body_part.x - snake_body[body_idx - 1].x,
                        body_part.x - snake_body[body_idx + 1].x,
                    )
                    y_offsets = (
                        body_part.y - snake_body[body_idx - 1].y,
                        body_part.y - snake_body[body_idx + 1].y,
                    )

                    snake_direction_pre = DirectionUtil.direction_to_reach_field(
                        from_position=snake_body[body_idx - 1], to_position=body_part
                    )
                    snake_direction_post = DirectionUtil.direction_to_reach_field(
                        from_position=body_part, to_position=snake_body[body_idx + 1]
                    )
                    snake_direction_pre = (
                        snake_direction_pre
                        if snake_direction_pre is not None
                        else Direction.UP
                    )
                    snake_direction_post = (
                        snake_direction_post
                        if snake_direction_post is not None
                        else Direction.UP
                    )

                    # Draw small connector pieces over the grid
                    if (
                        snake_direction_pre == Direction.RIGHT
                        or snake_direction_post == Direction.LEFT
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min - GRID_WIDTH,
                                p_y_min,
                                GRID_WIDTH,
                                p_y_max - p_y_min,
                            ),
                            0,
                        )
                    if (
                        snake_direction_pre == Direction.LEFT
                        or snake_direction_post == Direction.RIGHT
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_max, p_y_min, GRID_WIDTH, p_y_max - p_y_min
                            ),
                            0,
                        )
                    if (
                        snake_direction_pre == Direction.DOWN
                        or snake_direction_post == Direction.UP
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min,
                                p_y_min - GRID_WIDTH,
                                p_x_max - p_x_min,
                                GRID_WIDTH,
                            ),
                            0,
                        )
                    if (
                        snake_direction_pre == Direction.UP
                        or snake_direction_post == Direction.DOWN
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_max, p_x_max - p_x_min, GRID_WIDTH
                            ),
                            0,
                        )

                    # draw the body tiles, round corners where appropriate
                    if (
                        snake_direction_pre == Direction.DOWN
                        and snake_direction_post == Direction.RIGHT
                    ) or (
                        snake_direction_pre == Direction.LEFT
                        and snake_direction_post == Direction.UP
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min
                            ),
                            0,
                            border_bottom_left_radius=BORDER_RADIUS,
                        )
                    elif (
                        snake_direction_pre == Direction.RIGHT
                        and snake_direction_post == Direction.UP
                    ) or (
                        snake_direction_pre == Direction.DOWN
                        and snake_direction_post == Direction.LEFT
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min
                            ),
                            0,
                            border_bottom_right_radius=BORDER_RADIUS,
                        )
                    elif (
                        snake_direction_pre == Direction.UP
                        and snake_direction_post == Direction.RIGHT
                    ) or (
                        snake_direction_pre == Direction.LEFT
                        and snake_direction_post == Direction.DOWN
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min
                            ),
                            0,
                            border_top_left_radius=BORDER_RADIUS,
                        )
                    elif (
                        snake_direction_pre == Direction.RIGHT
                        and snake_direction_post == Direction.DOWN
                    ) or (
                        snake_direction_pre == Direction.UP
                        and snake_direction_post == Direction.LEFT
                    ):
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min
                            ),
                            0,
                            border_top_right_radius=BORDER_RADIUS,
                        )
                    else:
                        pygame.draw.rect(
                            surface,
                            snake_color,
                            pygame.Rect(
                                p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min
                            ),
                            0,
                        )

        # draw food
        for f in board.food:
            center = np.array([f.x + 0.5, f.y + 0.5])

            radius_pg = int(0.8 * self.pixel_per_field / 2 - GRID_WIDTH / 2)
            center_pg = self.game_to_pixel_coordinates(center)
            
            if self.view_radius != -1:
                in_view_radius = len(grid_viewable_by_snake[f.y][f.x]) > 0
            else:
                in_view_radius = True
            
            if in_view_radius or f.spawn_turn == board.turn:
                grid_color = self.color_palette.food
            else:
                grid_color = GameRenderer.mix_colors(
                    self.color_palette.food, DarkFieldColor.grid, 0.2
                )

            # TODO draw a little bit darker if on a hazard
            
            pygame.draw.circle(surface, grid_color, center_pg, radius_pg)

        # lasers fired in the last turn, drawn as a translucent beam in the color of the shooter
        laser_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for laser in board.lasers:
            shooter = board.get_alive_or_dead_snake_by_id(laser.snake_id)
            color = shooter.snake_color if shooter is not None and shooter.snake_color is not None else (255, 0, 0)
            horizontal = laser.direction in (Direction.LEFT, Direction.RIGHT)
            for cell in laser.cells:
                # beam through the center of the cell along the laser direction
                if horizontal:
                    pts = np.array([[cell.x, cell.y + 0.4], [cell.x + 1, cell.y + 0.6]])
                else:
                    pts = np.array([[cell.x + 0.4, cell.y], [cell.x + 0.6, cell.y + 1]])
                pts_pg = self.game_to_pixel_coordinates(pts)
                x_min, y_min = pts_pg.min(axis=0)
                x_max, y_max = pts_pg.max(axis=0)
                pygame.draw.rect(laser_surface, (*color[:3], 180), pygame.Rect(x_min, y_min, x_max - x_min, y_max - y_min))
        surface.blit(laser_surface, laser_surface.get_rect())

        # translucent hazards above everything else TODO: blit it
        blend_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for hazard in board.hazards:
            pts = [[hazard.x, hazard.y], [hazard.x + 1, hazard.y + 1]]

            pts = np.array(pts)
            pts_pg = self.game_to_pixel_coordinates(pts)

            p_x_min = min(pts_pg[:, 0]) + GRID_WIDTH
            p_x_max = max(pts_pg[:, 0]) - GRID_WIDTH

            p_y_min = min(pts_pg[:, 1]) + GRID_WIDTH
            p_y_max = max(pts_pg[:, 1]) - GRID_WIDTH

            pygame.draw.rect(
                blend_surface,
                self.color_palette.hazard,
                pygame.Rect(p_x_min, p_y_min, p_x_max - p_x_min, p_y_max - p_y_min),
                0,
            )
        surface.blit(blend_surface, blend_surface.get_rect())

    def render_leaderboard(self, board: BoardState, surface: pygame.Surface):
        """
        Leaderboard zeichnen
        :param board: aktuelles Spiel
        :param surface: pygame surface (Fenster)
        :return:
        """
        assert self.color_palette

        surface.fill(self.color_palette.background)
        # add some rounded edges
        pygame.draw.rect(
            surface,
            self.color_palette.score_board,
            (0, 0, *surface.get_size()),
            border_radius=5,
        )

        surface_width = surface.get_width()
        snakes = board.get_all_snakes_sorted(reverse=True)

        text_color = self.color_palette.font_color

        padding_content_left = 20

        for i in range(len(snakes)):
            snake = snakes[i]

            x_start = LEADERBOARD_ITEM_PADDING // 2
            y_start = i * LEADERBOARD_ITEM_HEIGHT + (i + 1) * LEADERBOARD_ITEM_PADDING

            snake_color = snake.snake_color

            snake_health = max(snake.health, 0)
            snake_text_color = text_color

            if snake.elimination_event is not None:
                snake_eliminated_cause = snake.elimination_event.cause
                snake_eliminated_cause_text = (
                    GameRenderer.snake_death_reason(snake, board=board)
                    if snake_eliminated_cause is not None
                    else None
                )
            else:
                snake_eliminated_cause_text = None

            if not snake.is_alive():
                snake_text_color = GameRenderer.mix_colors(
                    snake_text_color, self.color_palette.font_color, 0.3
                )
                snake_color = GameRenderer.mix_colors(
                    snake_color, self.color_palette.background, 0.5
                )

            snake_latency_text = "{} ms".format(
                snake.latency if snake.latency is not None else ""
            )

            textsurface_snake_name = self.myfont_name.render(
                snake.snake_name, True, snake_text_color
            )
            textsurface_snake_length = self.myfont_name.render(
                str(snake.get_length()), True, snake_text_color
            )
            if snake.squad:
                textsurface_snake_squad = self.myfont_latency.render(
                    f"Squad {snake.squad}", True, snake_text_color
                )
            textsurface_eliminated_cause = self.myfont_die_reason.render(
                snake_eliminated_cause_text, True, snake_text_color
            )
            textsurface_latency = self.myfont_latency.render(
                snake_latency_text, True, snake_text_color
            )

            textsurface_snake_length_rect = textsurface_snake_length.get_rect()
            textsurface_latency_rect = textsurface_latency.get_rect()

            surface.blit(
                textsurface_snake_name, (x_start + padding_content_left, y_start)
            )
            surface.blit(
                textsurface_snake_length,
                (
                    x_start
                    + surface_width
                    - textsurface_snake_length_rect.width
                    - LEADERBOARD_ITEM_PADDING,
                    y_start,
                ),
            )

            if snake.squad:
                surface.blit(
                    textsurface_snake_squad,
                    (x_start + padding_content_left, y_start + 25),
                )
            surface.blit(
                textsurface_latency,
                (
                    x_start
                    + surface_width
                    - textsurface_latency_rect.width
                    - LEADERBOARD_ITEM_PADDING,
                    y_start + 25,
                ),
            )

            eliminated_reason_y = y_start + 50

            surface.blit(
                textsurface_eliminated_cause,
                (x_start + padding_content_left, eliminated_reason_y),
            )

            bar_y_start = y_start + 50

            health_bar_height = 20

            color_rect = pygame.Rect(x_start, y_start, 5, LEADERBOARD_ITEM_HEIGHT - 25)
            AAfilledRoundedRect(surface, color_rect, snake_color, 1.0)

            # background_bar_color = GameRenderer.mix_colors(snake.snake_color, self.field_color.grid_background, 0.5)
            # background_bar_rect = pygame.Rect(x_start, bar_y_start, surface_width, health_bar_height)
            # pygame.draw.rect(surface, background_bar_color, background_bar_rect)
            # AAfilledRoundedRect(surface, background_bar_rect, background_bar_color, 1.0)

            # snake_health = 1
            if snake.is_alive() and snake_health > 0:
                bar_rect = pygame.Rect(
                    x_start + padding_content_left,
                    bar_y_start,
                    snake_health
                    / 100
                    * (surface_width - padding_content_left - LEADERBOARD_ITEM_PADDING),
                    health_bar_height,
                )
                # pygame.draw.rect(surface, snake_info.color, bar_rect)
                AAfilledRoundedRect(surface, bar_rect, snake.snake_color, 1.0)

    @staticmethod
    def snake_death_reason(snake: Snake, board: BoardState):
        ee = snake.elimination_event
        ec = ee.cause

        if ec == EliminatedCause.EliminatedByCollision:
            s = board.get_alive_or_dead_snake_by_id(ee.by)
            return "Ran into {}'s body".format(s.snake_name)
        elif ec == EliminatedCause.EliminatedByHeadToHeadCollision:
            s = board.get_alive_or_dead_snake_by_id(ee.by)
            return "Lost head-to-head with {}".format(s.snake_name)
        elif ec == EliminatedCause.EliminatedByOutOfBounds:
            return "Moved out of bounds"
        elif ec == EliminatedCause.EliminatedByOutOfHealth:
            return "Out of health"
        elif ec == EliminatedCause.EliminatedByHazard:
            return "Eliminated by hazard"
        elif ec == EliminatedCause.EliminatedByLaser:
            if ee.by == snake.snake_id:
                return "Shot itself"
            s = board.get_alive_or_dead_snake_by_id(ee.by)
            return "Lasered by {}".format(s.snake_name)
        elif ec == EliminatedCause.EliminatedBySelfCollision:
            return "Collided with itself"
        else:
            print("WARNING: unknown eliminated cause:", ec)
            return ""

    @staticmethod
    def mix_colors(color_a, color_b, ratio):
        """
        Mischt zwei Farben
        :param color_a:
        :param color_b:
        :param ratio: Verhältnis der Mischung. 0 entspricht nur Farbe B und 1 nur Farbe A
        :return:
        """
        m = ratio * np.array(color_a) + (1 - ratio) * np.array(color_b)

        return tuple([int(i) for i in m])

    @staticmethod
    def mix_multiple_color(colors):
        """
        Mischt eine Liste von Farben
        :param colors:
        :param ratio:
        :return:
        """
        m = np.zeros(3)
        for c in colors:
            m += np.array(c)

        m /= len(colors)

        return tuple([int(i) for i in m])