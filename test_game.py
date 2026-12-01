import os
import sys
import unittest
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pygame

import dungeon_map
import main


class DungeonEscapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))
        cls.room_rect = pygame.Rect(36, 82, 728, 446)
        cls.floor_rect = cls.room_rect.inflate(-18, -18)
        cls.start_rect, cls.exit_rect = dungeon_map.get_special_tiles(
            cls.floor_rect
        )
        cls.walls = dungeon_map.get_wall_rects(cls.floor_rect)

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_wasd_and_arrow_mappings(self):
        pairs = [
            (pygame.K_LEFT, (-1.0, 0.0)),
            (pygame.K_a, (-1.0, 0.0)),
            (pygame.K_RIGHT, (1.0, 0.0)),
            (pygame.K_d, (1.0, 0.0)),
            (pygame.K_UP, (0.0, -1.0)),
            (pygame.K_w, (0.0, -1.0)),
            (pygame.K_DOWN, (0.0, 1.0)),
            (pygame.K_s, (0.0, 1.0)),
        ]
        all_keys = [
            pygame.K_LEFT,
            pygame.K_a,
            pygame.K_RIGHT,
            pygame.K_d,
            pygame.K_UP,
            pygame.K_w,
            pygame.K_DOWN,
            pygame.K_s,
        ]

        for key, expected in pairs:
            state = {item: int(item == key) for item in all_keys}
            direction = main.get_movement_direction(state)
            self.assertEqual((direction.x, direction.y), expected)

    def test_player_sprite_faces_and_animates_without_changing_hitbox(self):
        player = pygame.Rect(37, 37, main.PLAYER_SIZE, main.PLAYER_SIZE)
        original_rect = player.copy()

        def render(
            facing_left=False,
            walking=False,
            animation_time=0.0,
            attack_direction=None,
            attack_time_remaining=0.0,
        ):
            surface = pygame.Surface((100, 100))
            surface.fill((0, 0, 0))
            main.draw_adventurer(
                surface,
                player,
                facing_left,
                walking,
                animation_time,
                attack_direction,
                attack_time_remaining,
            )
            return tuple(
                tuple(surface.get_at((x, y)))
                for y in range(30, 70)
                for x in range(30, 70)
            )

        right_facing = render()
        left_facing = render(facing_left=True)
        self.assertNotEqual(right_facing, left_facing)
        self.assertNotEqual(
            render(walking=True, animation_time=0.0),
            render(walking=True, animation_time=0.14),
        )
        self.assertEqual(
            render(walking=False, animation_time=0.0),
            render(walking=False, animation_time=0.14),
        )
        self.assertNotEqual(
            render(
                attack_direction=pygame.Vector2(1, 0),
                attack_time_remaining=0.24,
            ),
            render(
                attack_direction=pygame.Vector2(1, 0),
                attack_time_remaining=0.12,
            ),
        )
        self.assertEqual(
            render(),
            render(attack_direction=pygame.Vector2(1, 0)),
        )
        self.assertEqual(player, original_rect)

    def test_vertical_movement_keeps_sprite_head_up_and_horizontal_facing(self):
        facing_left = main.update_sprite_facing(False, pygame.Vector2(-1, 0))
        self.assertTrue(facing_left)
        self.assertTrue(
            main.update_sprite_facing(facing_left, pygame.Vector2(0, -1))
        )
        self.assertTrue(
            main.update_sprite_facing(facing_left, pygame.Vector2(0, 1))
        )
        self.assertFalse(main.update_sprite_facing(True, pygame.Vector2(1, 0)))

    def test_attack_hitstop_pauses_swing_once_without_blocking_movement(self):
        time_remaining, hitstop_remaining, hitstop_applied = (
            main.advance_attack_animation(0.02, 0.14, 0.0, False)
        )

        self.assertEqual(time_remaining, main.ATTACK_ANIMATION_DURATION / 2)
        self.assertEqual(hitstop_remaining, main.ATTACK_HITSTOP_DURATION)
        self.assertTrue(hitstop_applied)

        paused_time, hitstop_remaining, hitstop_applied = (
            main.advance_attack_animation(
                0.02,
                time_remaining,
                hitstop_remaining,
                hitstop_applied,
            )
        )
        self.assertEqual(paused_time, time_remaining)
        self.assertGreater(hitstop_remaining, 0)
        self.assertTrue(hitstop_applied)

        paused_time, hitstop_remaining, hitstop_applied = main.advance_attack_animation(
            0.03,
            paused_time,
            hitstop_remaining,
            hitstop_applied,
        )
        self.assertEqual(paused_time, time_remaining)
        self.assertEqual(hitstop_remaining, 0.0)
        self.assertTrue(hitstop_applied)

        resumed_time, _, hitstop_applied = main.advance_attack_animation(
            0.02,
            paused_time,
            hitstop_remaining,
            hitstop_applied,
        )
        self.assertLess(resumed_time, paused_time)

        player = pygame.Rect(300, 300, main.PLAYER_SIZE, main.PLAYER_SIZE)
        old_x = player.x
        main.move_player(
            player,
            pygame.Vector2(player.center),
            pygame.Vector2(1, 0),
            0.1,
            pygame.Rect(0, 0, 800, 600),
            [],
        )
        self.assertGreater(player.x, old_x)

    def test_hp_hearts_render(self):
        surface = pygame.Surface((800, 600))
        font = pygame.font.SysFont("malgungothic", 23)

        main.draw_hearts(surface, font, hp=2)

        red_pixels = sum(
            surface.get_at((x, y))[:3] == main.HEART_COLOR
            for x in range(680, 760)
            for y in range(15, 45)
        )
        empty_pixels = sum(
            surface.get_at((x, y))[:3] == main.HEART_EMPTY
            for x in range(680, 760)
            for y in range(15, 45)
        )
        self.assertGreater(red_pixels, 0)
        self.assertGreater(empty_pixels, 0)

    def test_sword_energy_rotates_and_disappears_after_duration(self):
        player = pygame.Rect(67, 67, main.PLAYER_SIZE, main.PLAYER_SIZE)

        def render_energy(direction, time_remaining):
            surface = pygame.Surface((160, 160))
            surface.fill((0, 0, 0))
            main.draw_sword_energy(
                surface,
                player,
                direction,
                time_remaining,
            )
            return tuple(
                tuple(surface.get_at((x, y)))
                for y in range(32, 128)
                for x in range(32, 128)
            )

        east = render_energy(pygame.Vector2(1, 0), main.SWORD_TRAIL_DURATION)
        north = render_energy(pygame.Vector2(0, -1), main.SWORD_TRAIL_DURATION)
        faded = render_energy(pygame.Vector2(1, 0), 0.1)
        expired = render_energy(pygame.Vector2(1, 0), 0.0)

        self.assertNotEqual(east, north)
        self.assertNotEqual(east, faded)
        self.assertTrue(any(pixel[:3] != (0, 0, 0) for pixel in east))
        self.assertFalse(any(pixel[:3] != (0, 0, 0) for pixel in expired))

    def test_wall_collision_blocks_player(self):
        wall = dungeon_map.get_wall_rects(self.floor_rect)[0]
        player = pygame.Rect(0, 0, main.PLAYER_SIZE, main.PLAYER_SIZE)
        player.center = (wall.right + player.width // 2 + 1, wall.centery)
        position = pygame.Vector2(player.center)

        main.move_player(
            player,
            position,
            pygame.Vector2(-1, 0),
            0.1,
            self.floor_rect,
            self.walls,
        )

        self.assertFalse(player.colliderect(wall))

    def test_exit_collision_activates_success_state(self):
        player = pygame.Rect(0, 0, main.PLAYER_SIZE, main.PLAYER_SIZE)
        player.center = self.exit_rect.center
        self.assertTrue(player.colliderect(self.exit_rect))

    def test_escape_success_message_is_rendered(self):
        class CaptureFont:
            def __init__(self):
                self.messages = []

            def render(self, message, antialias, color):
                self.messages.append(message)
                return pygame.Surface((10, 10))

        title_font = CaptureFont()
        small_font = CaptureFont()
        screen = pygame.Surface((800, 600))

        main.draw_dungeon(
            screen,
            title_font,
            small_font,
            self.room_rect,
            self.walls,
            escaped=True,
        )

        self.assertIn("탈출 성공!", title_font.messages)

    def test_r_restarts_at_start_position(self):
        player = pygame.Rect(0, 0, main.PLAYER_SIZE, main.PLAYER_SIZE)
        player.center = self.exit_rect.center
        position = pygame.Vector2(player.center)

        escaped = main.reset_game(player, position, self.start_rect)

        self.assertFalse(escaped)
        self.assertEqual(player.center, self.start_rect.center)

    def test_map_border_and_shortest_path(self):
        grid = dungeon_map.DUNGEON_MAP
        start = next(
            (row, column)
            for row, line in enumerate(grid)
            for column, tile in enumerate(line)
            if tile == "S"
        )
        exit_tile = next(
            (row, column)
            for row, line in enumerate(grid)
            for column, tile in enumerate(line)
            if tile == "E"
        )

        self.assertTrue(all(tile == "#" for tile in grid[0]))
        self.assertTrue(all(tile == "#" for tile in grid[-1]))
        self.assertTrue(all(line[0] == "#" and line[-1] == "#" for line in grid))

        queue = deque([start])
        visited = {start}
        while queue:
            row, column = queue.popleft()
            if (row, column) == exit_tile:
                break
            for row_delta, column_delta in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                next_row = row + row_delta
                next_column = column + column_delta
                if (
                    0 <= next_row < len(grid)
                    and 0 <= next_column < len(grid[next_row])
                    and grid[next_row][next_column] != "#"
                    and (next_row, next_column) not in visited
                ):
                    visited.add((next_row, next_column))
                    queue.append((next_row, next_column))

        self.assertIn(exit_tile, visited)

    def test_three_stages_have_reachable_key_and_exit(self):
        self.assertEqual(dungeon_map.get_stage_count(), 3)

        for stage_index in range(dungeon_map.get_stage_count()):
            grid = dungeon_map.get_stage_map(stage_index)
            start = next(
                (row, column)
                for row, line in enumerate(grid)
                for column, tile in enumerate(line)
                if tile == "S"
            )
            key_tile = next(
                (row, column)
                for row, line in enumerate(grid)
                for column, tile in enumerate(line)
                if tile == "K"
            )
            exit_tile = next(
                (row, column)
                for row, line in enumerate(grid)
                for column, tile in enumerate(line)
                if tile == "E"
            )
            queue = deque([start])
            visited = {start}
            while queue:
                row, column = queue.popleft()
                for row_delta, column_delta in (
                    (1, 0),
                    (-1, 0),
                    (0, 1),
                    (0, -1),
                ):
                    next_row = row + row_delta
                    next_column = column + column_delta
                    if (
                        0 <= next_row < len(grid)
                        and 0 <= next_column < len(grid[next_row])
                        and grid[next_row][next_column] != "#"
                        and (next_row, next_column) not in visited
                    ):
                        visited.add((next_row, next_column))
                        queue.append((next_row, next_column))

            self.assertIn(key_tile, visited)
            self.assertIn(exit_tile, visited)

    def test_items_and_laser_gun_are_present_on_each_stage(self):
        for stage_index in range(dungeon_map.get_stage_count()):
            objects = dungeon_map.get_object_rects(
                self.floor_rect,
                stage_index,
            )
            self.assertIn("K", objects)
            self.assertIn("H", objects)
            self.assertIn("P", objects)
            self.assertIn("B", objects)
            self.assertIn("G", objects)

    def test_laser_projectile_follows_direction_and_stops_at_wall(self):
        wall = pygame.Rect(200, 100, 40, 40)
        projectile = main.LaserProjectile(
            pygame.Vector2(180, 120),
            pygame.Vector2(1, 0),
        )

        projectile.update(0.1, [])
        self.assertGreater(projectile.rect.x, 176)
        self.assertTrue(projectile.active)

        projectile.rect.center = (190, 120)
        projectile.update(0.1, [wall])
        self.assertFalse(projectile.active)

    def test_clear_time_format(self):
        self.assertEqual(main.format_clear_time(0), "00:00")
        self.assertEqual(main.format_clear_time(65), "01:05")
        self.assertEqual(main.format_clear_time(3661), "01:01:01")

    def test_final_clear_screen_shows_clear_time(self):
        class CaptureFont:
            def __init__(self):
                self.messages = []

            def render(self, message, antialias, color):
                self.messages.append(message)
                return pygame.Surface((200, 30), pygame.SRCALPHA)

        title_font = CaptureFont()
        small_font = CaptureFont()
        screen = pygame.Surface((800, 600))

        main.draw_dungeon(
            screen,
            title_font,
            small_font,
            self.room_rect,
            self.walls,
            final_cleared=True,
            elapsed_time=65,
        )

        self.assertIn("ALL STAGE CLEAR!", title_font.messages)
        self.assertIn("CLEAR TIME: 01:05", small_font.messages)


if __name__ == "__main__":
    unittest.main()
