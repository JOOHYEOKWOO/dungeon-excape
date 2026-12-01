import pygame


GOBLIN_HP = 2
GOBLIN_SPEED = 150
ORC_HP = 5
ORC_SPEED = 65
ORC_CONTACT_DAMAGE = 2
SKELETON_MAGE_HP = 10
SKELETON_MAGE_SPEED = 45
MAGE_ATTACK_INTERVAL = 3.5
MAGE_TELEGRAPH_DURATION = 1.0
MAGE_AREA_DAMAGE = 1


class Monster:
    def __init__(self, spawn_rect, hp, speed, color, contact_damage=1, size=24):
        self.spawn_center = tuple(spawn_rect.center)
        self.rect = pygame.Rect(0, 0, size, size)
        self.rect.center = self.spawn_center
        self.position = pygame.Vector2(self.spawn_center)
        self.max_hp = hp
        self.hp = hp
        self.speed = speed
        self.color = color
        self.contact_damage = contact_damage

    @property
    def alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)

    def move_toward(self, target_rect, delta_time, walls, bounds):
        if not self.alive:
            return
        direction = pygame.Vector2(target_rect.center) - self.position
        if direction.length_squared() == 0:
            return
        direction.normalize_ip()
        for axis in (0, 1):
            old = self.position[axis]
            self.position[axis] += direction[axis] * self.speed * delta_time
            self.rect.center = (round(self.position.x), round(self.position.y))
            self.rect.clamp_ip(bounds)
            self.position.update(self.rect.center)
            if any(self.rect.colliderect(wall) for wall in walls):
                self.position[axis] = old
                self.rect.center = (round(self.position.x), round(self.position.y))

    def update(self, delta_time, target_rect, walls, bounds):
        self.move_toward(target_rect, delta_time, walls, bounds)
        return False

    def draw(self, screen):
        if not self.alive:
            return
        pygame.draw.ellipse(screen, self.color, self.rect)
        pygame.draw.circle(screen, (245, 230, 190), (self.rect.centerx - 4, self.rect.centery - 2), 2)
        pygame.draw.circle(screen, (245, 230, 190), (self.rect.centerx + 4, self.rect.centery - 2), 2)
        bar = pygame.Rect(self.rect.left, self.rect.top - 6, self.rect.width, 3)
        pygame.draw.rect(screen, (65, 30, 30), bar)
        bar.width = round(bar.width * self.hp / self.max_hp)
        pygame.draw.rect(screen, (220, 70, 70), bar)

    def reset(self):
        self.hp = self.max_hp
        self.position.update(self.spawn_center)
        self.rect.center = self.spawn_center


class Goblin(Monster):
    def __init__(self, spawn_rect):
        super().__init__(spawn_rect, GOBLIN_HP, GOBLIN_SPEED, (70, 180, 90), 1, 20)


class Orc(Monster):
    def __init__(self, spawn_rect):
        super().__init__(spawn_rect, ORC_HP, ORC_SPEED, (155, 90, 55), ORC_CONTACT_DAMAGE, 30)


class SkeletonMage(Monster):
    """보스는 예고 후 플레이 영역 전체를 덮는 원형 마법을 시전한다."""

    def __init__(self, spawn_rect):
        super().__init__(
            spawn_rect,
            SKELETON_MAGE_HP,
            SKELETON_MAGE_SPEED,
            (170, 125, 220),
            1,
            32,
        )
        self.attack_timer = MAGE_ATTACK_INTERVAL
        self.telegraph_remaining = 0.0

    @property
    def telegraphing(self):
        return self.telegraph_remaining > 0

    def update(self, delta_time, target_rect, walls, bounds):
        if not self.alive:
            return False
        self.move_toward(target_rect, delta_time, walls, bounds)
        if self.telegraph_remaining > 0:
            self.telegraph_remaining = max(0.0, self.telegraph_remaining - delta_time)
            if self.telegraph_remaining == 0:
                self.attack_timer = MAGE_ATTACK_INTERVAL
                return True
        else:
            self.attack_timer -= delta_time
            if self.attack_timer <= 0:
                self.telegraph_remaining = MAGE_TELEGRAPH_DURATION
        return False

    def draw_telegraph(self, screen, bounds):
        if self.telegraphing:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((155, 45, 205, 48))
            screen.blit(overlay, (0, 0))
            pygame.draw.ellipse(screen, (230, 140, 255), bounds, 4)

    def reset(self):
        super().reset()
        self.attack_timer = MAGE_ATTACK_INTERVAL
        self.telegraph_remaining = 0.0


def create_monster(kind, spawn_rect):
    constructors = {
        "goblin": Goblin,
        "orc": Orc,
        "skeleton_mage": SkeletonMage,
    }
    return constructors[kind](spawn_rect)
