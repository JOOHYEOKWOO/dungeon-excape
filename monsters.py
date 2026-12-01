import random
from collections import deque

import pygame


GOBLIN_HP = 2
GOBLIN_SPEED = 150
ORC_HP = 5
ORC_SPEED = 65
ORC_CONTACT_DAMAGE = 2
SKELETON_MAGE_HP = 10
SKELETON_MAGE_SPEED = 45
MAGE_ATTACK_COOLDOWN = 2.0
MAGE_TELEGRAPH_DURATION = 1.0
MAGE_ATTACK_RADIUS = 48
MAGE_AREA_DAMAGE = 1
PIXEL_SIZE = 3


class Monster:
    sprite = ()
    palette = {}

    def __init__(self, spawn_rect, hp, speed, contact_damage=1, size=24):
        self.spawn_center = tuple(spawn_rect.center)
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = self.spawn_center
        self.position = pygame.Vector2(self.spawn_center)
        self.max_hp = hp
        self.hp = hp
        self.speed = speed
        self.contact_damage = contact_damage
        self._path = []
        self._path_target_cell = None
        self._path_refresh = 0.0

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)

    @staticmethod
    def _grid_for(walls):
        if not walls:
            return None
        tile = min(min(wall.width, wall.height) for wall in walls)
        origin_x = min(wall.left for wall in walls)
        origin_y = min(wall.top for wall in walls)
        right = max(wall.right for wall in walls)
        bottom = max(wall.bottom for wall in walls)
        columns = max(1, round((right - origin_x) / tile))
        rows = max(1, round((bottom - origin_y) / tile))
        blocked = set()
        for wall in walls:
            column = round((wall.left - origin_x) / tile)
            row = round((wall.top - origin_y) / tile)
            blocked.add((column, row))
        return tile, origin_x, origin_y, columns, rows, blocked

    @staticmethod
    def _cell_for(point, grid):
        tile, origin_x, origin_y, columns, rows, _ = grid
        column = round((point[0] - origin_x) / tile - 0.5)
        row = round((point[1] - origin_y) / tile - 0.5)
        return max(0, min(columns - 1, column)), max(0, min(rows - 1, row))

    @staticmethod
    def _find_path(start, goal, grid):
        tile, origin_x, origin_y, columns, rows, blocked = grid
        if start in blocked or goal in blocked:
            return []
        queue = deque([start])
        previous = {start: None}
        while queue:
            current = queue.popleft()
            if current == goal:
                break
            column, row = current
            for next_cell in ((column + 1, row), (column - 1, row),
                              (column, row + 1), (column, row - 1)):
                x, y = next_cell
                if (x < 0 or y < 0 or x >= columns or y >= rows
                        or next_cell in blocked or next_cell in previous):
                    continue
                previous[next_cell] = current
                queue.append(next_cell)
        if goal not in previous:
            return []
        path = []
        cell = goal
        while cell != start:
            path.append(cell)
            cell = previous[cell]
        path.reverse()
        return [
            pygame.Vector2(origin_x + (column + 0.5) * tile,
                           origin_y + (row + 0.5) * tile)
            for column, row in path
        ]

    def _move_to(self, waypoint, delta_time, walls, bounds):
        delta = pygame.Vector2(waypoint) - self.position
        if delta.length_squared() <= 1:
            return True
        delta.scale_to_length(min(delta.length(), self.speed * delta_time))
        for axis in (0, 1):
            old = self.position[axis]
            self.position[axis] += delta[axis]
            self.rect.center = (round(self.position.x), round(self.position.y))
            self.rect.clamp_ip(bounds)
            self.position.update(self.rect.center)
            if any(self.rect.colliderect(wall) for wall in walls):
                self.position[axis] = old
                self.rect.center = (round(self.position.x), round(self.position.y))
        return self.position.distance_to(waypoint) <= max(2, self.speed * delta_time)

    def move_toward(self, target_rect, delta_time, walls, bounds):
        if not self.alive:
            return
        grid = self._grid_for(walls)
        if grid is None:
            self._move_to(target_rect.center, delta_time, walls, bounds)
            return

        target_cell = self._cell_for(target_rect.center, grid)
        start_cell = self._cell_for(self.position, grid)
        self._path_refresh = max(0.0, self._path_refresh - delta_time)
        if (not self._path or target_cell != self._path_target_cell
                or self._path_refresh <= 0 or start_cell == self._path_target_cell):
            self._path = self._find_path(start_cell, target_cell, grid)
            self._path_target_cell = target_cell
            self._path_refresh = 0.3

        while self._path:
            if self._move_to(self._path[0], delta_time, walls, bounds):
                self._path.pop(0)
            else:
                break

    def update(self, delta_time, target_rect, walls, bounds):
        self.move_toward(target_rect, delta_time, walls, bounds)
        return False

    def draw(self, screen):
        if not self.alive:
            return
        rows = self.sprite
        sprite_width = max(map(len, rows))
        block = min(PIXEL_SIZE, max(1, self.rect.width // sprite_width))
        left = self.rect.centerx - sprite_width * block // 2
        top = self.rect.centery - len(rows) * block // 2
        for row_index, row in enumerate(rows):
            for column, pixel in enumerate(row):
                color = self.palette.get(pixel)
                if color is not None:
                    pygame.draw.rect(screen, color,
                        (left + column * block, top + row_index * block, block, block))
        bar = pygame.Rect(self.rect.left, self.rect.top - 6, self.rect.width, 3)
        pygame.draw.rect(screen, (65, 30, 30), bar)
        bar.width = round(bar.width * self.hp / self.max_hp)
        pygame.draw.rect(screen, (220, 70, 70), bar)

    def reset(self):
        self.hp = self.max_hp
        self.position.update(self.spawn_center)
        self.rect.center = self.spawn_center
        self._path = []
        self._path_target_cell = None
        self._path_refresh = 0.0


class Goblin(Monster):
    sprite = (
        "...gggg...", "..gggggg..", ".gssssssg.", ".sseesss.",
        "..gggggg..", "..gggggg..", ".gggggggg.", ".ggbggbgg.", "..bb..bb..",
    )
    palette = {"g": (47, 130, 64), "s": (203, 151, 105), "e": (255, 236, 119), "b": (66, 47, 38)}

    def __init__(self, spawn_rect):
        super().__init__(spawn_rect, GOBLIN_HP, GOBLIN_SPEED, 1, 24)


class Orc(Monster):
    sprite = (
        "...ooooo...", "..oooooooo.", ".oossssoo.", ".ssseesss.",
        ".ssssssss.", "..ssssssoo.", ".ooooooooo.", ".ooobboooo.",
        "..ooobooo..", "..bb...bb..",
    )
    palette = {"o": (120, 66, 43), "s": (184, 112, 78), "e": (255, 225, 125), "b": (51, 41, 38)}

    def __init__(self, spawn_rect):
        super().__init__(spawn_rect, ORC_HP, ORC_SPEED, ORC_CONTACT_DAMAGE, 30)


class MageAttackZone:
    def __init__(self, center):
        self.center = pygame.Vector2(center)
        self.remaining = MAGE_TELEGRAPH_DURATION
        self.radius = MAGE_ATTACK_RADIUS

    def update(self, delta_time):
        self.remaining = max(0.0, self.remaining - delta_time)
        return self.remaining <= 0.0

    def hits(self, target_rect):
        closest_x = max(target_rect.left, min(self.center.x, target_rect.right))
        closest_y = max(target_rect.top, min(self.center.y, target_rect.bottom))
        dx, dy = self.center.x - closest_x, self.center.y - closest_y
        return dx * dx + dy * dy <= self.radius * self.radius

    def draw(self, screen):
        progress = 1.0 - self.remaining / MAGE_TELEGRAPH_DURATION
        alpha = round(45 + 190 * progress)
        red = 150 + round(105 * progress)
        diameter = self.radius * 2 + 4
        marker = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        center = diameter // 2
        pygame.draw.circle(marker, (red, 20, 28, alpha), (center, center), self.radius)
        pygame.draw.circle(marker, (255, 35, 40, min(255, alpha + 15)),
                           (center, center), self.radius, max(2, round(2 + progress * 3)))
        screen.blit(marker, (round(self.center.x - center), round(self.center.y - center)))


class SkeletonMage(Monster):
    sprite = (
        "....wwwww....", "...wwwwwww...", "..wwsssssww..", "..wsssssssw..",
        "..wssseessw..", "..wsssssssw..", "...wwwww...", "..ppppppppp..",
        ".ppppppppppp.", ".ppp..ppp..pp.", "..pp..pp..pp..",
    )
    palette = {"w": (224, 218, 198), "s": (183, 177, 164), "e": (118, 231, 255), "p": (104, 60, 154)}

    def __init__(self, spawn_rect):
        super().__init__(spawn_rect, SKELETON_MAGE_HP, SKELETON_MAGE_SPEED, 1, 42)
        self.attack_cooldown = MAGE_ATTACK_COOLDOWN
        self.attack_zones = []
        self._random = random.Random()

    @property
    def telegraphing(self):
        return bool(self.attack_zones)

    def _start_volley(self, target_rect, bounds):
        inset = MAGE_ATTACK_RADIUS + 4
        safe_left, safe_right = bounds.left + inset, bounds.right - inset
        safe_top, safe_bottom = bounds.top + inset, bounds.bottom - inset
        player_center = pygame.Vector2(target_rect.center)
        player_center.x = max(safe_left, min(safe_right, player_center.x))
        player_center.y = max(safe_top, min(safe_bottom, player_center.y))
        centers = [player_center]
        for _ in range(2):
            centers.append((self._random.uniform(safe_left, safe_right),
                             self._random.uniform(safe_top, safe_bottom)))
        self.attack_zones = [MageAttackZone(center) for center in centers]

    def update(self, delta_time, target_rect, walls, bounds):
        if not self.alive:
            return False
        self.move_toward(target_rect, delta_time, walls, bounds)
        if not self.attack_zones:
            self.attack_cooldown -= delta_time
            if self.attack_cooldown <= 0:
                self._start_volley(target_rect, bounds)
            return False
        hit_player = False
        unresolved = []
        for zone in self.attack_zones:
            if zone.update(delta_time):
                hit_player = hit_player or zone.hits(target_rect)
            else:
                unresolved.append(zone)
        self.attack_zones = unresolved
        if not self.attack_zones:
            self.attack_cooldown = MAGE_ATTACK_COOLDOWN
        return hit_player

    def draw_telegraph(self, screen, bounds=None):
        for zone in self.attack_zones:
            zone.draw(screen)

    def reset(self):
        super().reset()
        self.attack_cooldown = MAGE_ATTACK_COOLDOWN
        self.attack_zones = []


def create_monster(kind, spawn_rect):
    constructors = {"goblin": Goblin, "orc": Orc, "skeleton_mage": SkeletonMage}
    if kind not in constructors:
        raise ValueError(f"Unknown monster kind: {kind}")
    return constructors[kind](spawn_rect)
