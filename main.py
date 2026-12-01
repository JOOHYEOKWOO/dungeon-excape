import pygame

import combat
import dungeon_map
import touch_controls

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 750
FPS = 60
PLAYER_SPEED = 220
PLAYER_SIZE = 26

BACKGROUND = (13, 15, 20)
FLOOR = (34, 36, 42)
FLOOR_LINE = (43, 45, 51)
WALL = (83, 75, 68)
WALL_EDGE = (130, 111, 87)
TEXT = (225, 219, 202)
MUTED_TEXT = (157, 157, 157)
EXIT_COLOR = (83, 184, 145)
SUCCESS_TEXT = (255, 224, 161)
HEART_COLOR = (224, 92, 92)
HEART_EMPTY = (92, 68, 68)
MAX_HP = 3
PIXEL_SIZE = 2
ATTACK_ANIMATION_DURATION = 0.25
ATTACK_HITSTOP_DURATION = 0.045
SWORD_TRAIL_DURATION = 0.2
SWORD_TRAIL_SIZE = 96

HAIR_DARK = (63, 39, 29)
HAIR = (112, 69, 43)
SKIN = (239, 184, 135)
CAPE_DARK = (119, 31, 42)
CAPE = (190, 43, 55)
ARMOR_DARK = (30, 55, 96)
ARMOR = (45, 99, 170)
ARMOR_LIGHT = (82, 148, 218)
BOOT = (74, 48, 37)
SWORD = (220, 229, 232)
SWORD_EDGE = (130, 157, 168)
SWORD_HILT = (222, 174, 76)
TRAIL_ORANGE = (255, 116, 22)
TRAIL_GOLD = (255, 174, 24)
TRAIL_YELLOW = (255, 239, 82)
TRAIL_WHITE = (255, 255, 235)
LASER_COLOR = (92, 210, 255)
LASER_CORE = (210, 245, 255)
KEY_COLOR = (255, 210, 74)
SPEED_COLOR = (82, 220, 190)
SHIELD_COLOR = (122, 154, 255)
LASER_SPEED = 520
LASER_COOLDOWN = 0.28
SPEED_DURATION = 8.0
SHIELD_DURATION = 8.0


class LaserProjectile:
    def __init__(self, position, direction):
        direction = pygame.Vector2(direction)
        if direction.length_squared() == 0:
            direction.update(1, 0)
        else:
            direction.normalize_ip()
        self.direction = direction
        self.rect = pygame.Rect(
            round(position.x - 4),
            round(position.y - 4),
            8,
            8,
        )
        self.active = True

    def update(self, delta_time, walls):
        if not self.active:
            return
        self.rect.x += round(self.direction.x * LASER_SPEED * delta_time)
        self.rect.y += round(self.direction.y * LASER_SPEED * delta_time)
        if any(self.rect.colliderect(wall) for wall in walls):
            self.active = False

    def collides_with(self, target_rect):
        return self.active and self.rect.colliderect(target_rect)

    def draw(self, screen):
        if not self.active:
            return
        pygame.draw.circle(screen, LASER_COLOR, self.rect.center, 7)
        pygame.draw.circle(screen, LASER_CORE, self.rect.center, 3)


def draw_hearts(screen, small_font, hp=MAX_HP):
    hp_label = small_font.render("HP", True, TEXT)
    screen.blit(hp_label, (650, 22))

    for index in range(MAX_HP):
        center_x = 690 + index * 28
        center_y = 29
        color = HEART_COLOR if index < hp else HEART_EMPTY
        pygame.draw.circle(screen, color, (center_x - 5, center_y), 7)
        pygame.draw.circle(screen, color, (center_x + 5, center_y), 7)
        pygame.draw.polygon(
            screen,
            color,
            (
                (center_x - 12, center_y + 2),
                (center_x + 12, center_y + 2),
                (center_x, center_y + 13),
            ),
        )


def draw_adventurer(
    screen,
    player_rect,
    facing_left,
    walking,
    animation_time,
    attack_direction=None,
    attack_time_remaining=0.0,
):
    frame = int(animation_time / 0.14) % 2 if walking else 0
    left_boot_y = 12 if frame == 0 else 14
    right_boot_y = 14 if frame == 0 else 12
    pixels = (
        ((3, 3, 7, 9), CAPE_DARK),
        ((4, 3, 5, 8), CAPE),
        ((2, 7, 2, 4), CAPE),
        ((9, 7, 2, 4), CAPE),
        ((4, 10, 2, 4), ARMOR_DARK),
        ((7, 10, 2, 4), ARMOR_DARK),
        ((4, left_boot_y, 2, 2), BOOT),
        ((7, right_boot_y, 2, 2), BOOT),
        ((3, 6, 7, 5), ARMOR_DARK),
        ((4, 6, 5, 5), ARMOR),
        ((5, 7, 2, 2), ARMOR_LIGHT),
        ((3, 7, 1, 3), SKIN),
        ((4, 1, 5, 5), HAIR_DARK),
        ((5, 2, 3, 3), SKIN),
        ((5, 1, 3, 1), HAIR),
        ((4, 2, 1, 3), HAIR),
        ((8, 2, 1, 3), HAIR),
        ((6, 3, 1, 1), HAIR_DARK),
    )
    swinging = attack_direction is not None and attack_time_remaining > 0
    if not swinging:
        pixels += (
            ((9, 7, 1, 3), SKIN),
            ((10, 9, 2, 1), SWORD_HILT),
            ((10, 8, 3, 1), SWORD_HILT),
            ((11, 5, 1, 3), SWORD_EDGE),
            ((12, 5, 1, 3), SWORD),
            ((12, 4, 1, 1), SWORD),
        )

    canvas_width, canvas_height = 13, 16
    origin_x = player_rect.centerx - canvas_width * PIXEL_SIZE // 2
    origin_y = player_rect.centery - canvas_height * PIXEL_SIZE // 2

    for (x, y, width, height), color in pixels:
        if facing_left:
            x = canvas_width - x - width

        pygame.draw.rect(
            screen,
            color,
            (
                origin_x + x * PIXEL_SIZE,
                origin_y + y * PIXEL_SIZE,
                width * PIXEL_SIZE,
                height * PIXEL_SIZE,
            ),
        )

    if swinging:
        draw_sword_swing(
            screen,
            player_rect,
            attack_direction,
            attack_time_remaining,
        )


def draw_sword_swing(screen, player_rect, attack_direction, time_remaining):
    direction = pygame.Vector2(attack_direction)
    if direction.length_squared() == 0:
        direction.update(1, 0)
    else:
        direction.normalize_ip()

    progress = 1 - time_remaining / ATTACK_ANIMATION_DURATION
    swing_direction = direction.rotate(-65 + 130 * progress)
    side = pygame.Vector2(-direction.y, direction.x)
    center = pygame.Vector2(player_rect.center)
    shoulder = center + direction * 1 + side * 6
    elbow = center + swing_direction * 5 + side * 9
    grip = center + swing_direction * 12 + side * 8
    guard = grip + swing_direction * 3
    blade_start = grip + swing_direction * 5
    blade_tip = grip + swing_direction * 19
    blade_side = pygame.Vector2(-swing_direction.y, swing_direction.x)

    pygame.draw.line(screen, ARMOR_DARK, shoulder, elbow, 5)
    pygame.draw.line(screen, SKIN, elbow, grip, 4)
    pygame.draw.line(
        screen,
        SWORD_HILT,
        guard - blade_side * 4,
        guard + blade_side * 4,
        3,
    )
    pygame.draw.line(screen, SWORD_EDGE, blade_start, blade_tip, 4)
    pygame.draw.line(screen, SWORD, blade_start, blade_tip, 2)


def draw_sword_energy(screen, player_rect, attack_direction, time_remaining):
    if time_remaining <= 0:
        return

    direction = pygame.Vector2(attack_direction)
    if direction.length_squared() == 0:
        direction.update(1, 0)
    else:
        direction.normalize_ip()

    progress = 1 - time_remaining / SWORD_TRAIL_DURATION
    scale = 0.85 + 0.15 * progress
    alpha = round(255 * (time_remaining / SWORD_TRAIL_DURATION))
    center = pygame.Vector2(SWORD_TRAIL_SIZE / 2, SWORD_TRAIL_SIZE / 2)
    effect = pygame.Surface(
        (SWORD_TRAIL_SIZE, SWORD_TRAIL_SIZE),
        pygame.SRCALPHA,
    )

    bands = (
        (30, 20, TRAIL_ORANGE, alpha),
        (27, 21, TRAIL_GOLD, alpha),
        (24, 21, TRAIL_YELLOW, alpha),
        (22, 21, TRAIL_WHITE, alpha),
    )
    for outer_radius, inner_radius, color, band_alpha in bands:
        points = []
        for angle in range(-70, 71, 10):
            point = center + direction.rotate(angle) * (outer_radius * scale)
            points.append((round(point.x), round(point.y)))
        for angle in range(70, -71, -10):
            point = center + direction.rotate(angle) * (inner_radius * scale)
            points.append((round(point.x), round(point.y)))
        pygame.draw.polygon(effect, (*color, band_alpha), points)

    effect_position = (
        round(player_rect.centerx + direction.x * 5 - SWORD_TRAIL_SIZE / 2),
        round(player_rect.centery + direction.y * 5 - SWORD_TRAIL_SIZE / 2),
    )
    screen.blit(effect, effect_position)


def update_sprite_facing(facing_left, direction):
    if direction.x < 0:
        return True
    if direction.x > 0:
        return False
    return facing_left


def advance_attack_animation(
    delta_time,
    time_remaining,
    hitstop_remaining,
    hitstop_applied,
):
    if time_remaining <= 0:
        return 0.0, 0.0, hitstop_applied

    if hitstop_remaining > 0:
        return (
            time_remaining,
            max(0.0, hitstop_remaining - delta_time),
            hitstop_applied,
        )

    next_time = max(0.0, time_remaining - delta_time)
    midpoint = ATTACK_ANIMATION_DURATION / 2
    if not hitstop_applied and time_remaining > midpoint >= next_time:
        return midpoint, ATTACK_HITSTOP_DURATION, True

    return next_time, 0.0, hitstop_applied


def get_movement_direction(keys):
    horizontal = (
        int(keys[pygame.K_RIGHT] or keys[pygame.K_d])
        - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
    )
    vertical = (
        int(keys[pygame.K_DOWN] or keys[pygame.K_s])
        - int(keys[pygame.K_UP] or keys[pygame.K_w])
    )
    direction = pygame.Vector2(horizontal, vertical)

    if direction.length_squared() > 0:
        direction.normalize_ip()

    return direction


def clamp_player_position(player_position, bounds, player_size):
    player_position.x = max(
        bounds.left + player_size / 2,
        min(player_position.x, bounds.right - player_size / 2),
    )
    player_position.y = max(
        bounds.top + player_size / 2,
        min(player_position.y, bounds.bottom - player_size / 2),
    )


def move_player(
    player,
    player_position,
    direction,
    delta_time,
    floor_rect,
    walls,
    speed=PLAYER_SPEED,
):
    if direction.length_squared() == 0:
        return

    player_position.x += direction.x * speed * delta_time
    player.center = (round(player_position.x), round(player_position.y))
    clamp_player_position(player_position, floor_rect, player.width)
    player.center = (round(player_position.x), round(player_position.y))
    for wall in walls:
        if player.colliderect(wall):
            player_position.x -= direction.x * speed * delta_time
            player.center = (round(player_position.x), round(player_position.y))

    player_position.y += direction.y * speed * delta_time
    player.center = (round(player_position.x), round(player_position.y))
    clamp_player_position(player_position, floor_rect, player.width)
    player.center = (round(player_position.x), round(player_position.y))
    for wall in walls:
        if player.colliderect(wall):
            player_position.y -= direction.y * speed * delta_time
            player.center = (round(player_position.x), round(player_position.y))


def reset_game(player, player_position, start_rect):
    player.center = start_rect.center
    player_position.update(player.center)
    return False


def format_clear_time(total_seconds):
    total_seconds = max(0, int(total_seconds))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def draw_key(screen, rect):
    center = rect.center
    pygame.draw.circle(screen, KEY_COLOR, (center[0] - 5, center[1] - 4), 5)
    pygame.draw.line(
        screen,
        KEY_COLOR,
        (center[0], center[1] - 1),
        (center[0] + 9, center[1] + 8),
        4,
    )
    pygame.draw.line(
        screen,
        KEY_COLOR,
        (center[0] + 6, center[1] + 5),
        (center[0] + 9, center[1] + 2),
        3,
    )


def draw_item(screen, item_type, rect):
    center_x, center_y = rect.center
    if item_type == "H":
        pygame.draw.circle(screen, HEART_COLOR, (center_x - 5, center_y), 6)
        pygame.draw.circle(screen, HEART_COLOR, (center_x + 5, center_y), 6)
        pygame.draw.polygon(
            screen,
            HEART_COLOR,
            (
                (center_x - 11, center_y + 2),
                (center_x + 11, center_y + 2),
                (center_x, center_y + 13),
            ),
        )
    elif item_type == "P":
        pygame.draw.rect(screen, SPEED_COLOR, rect.inflate(-8, -8), border_radius=5)
        pygame.draw.polygon(
            screen,
            (235, 255, 245),
            (
                (center_x - 5, center_y - 8),
                (center_x + 7, center_y),
                (center_x - 1, center_y + 8),
                (center_x - 1, center_y + 2),
                (center_x - 8, center_y + 2),
            ),
        )
    elif item_type == "B":
        pygame.draw.rect(screen, SHIELD_COLOR, rect.inflate(-7, -7), border_radius=5)
        pygame.draw.polygon(
            screen,
            LASER_CORE,
            (
                (center_x, center_y - 9),
                (center_x + 8, center_y - 5),
                (center_x + 6, center_y + 7),
                (center_x, center_y + 11),
                (center_x - 6, center_y + 7),
                (center_x - 8, center_y - 5),
            ),
        )
    elif item_type == "G":
        gun = (
            ((-11, -5, 13, 5), (64, 78, 112)),
            ((-8, -7, 9, 2), LASER_CORE),
            ((-7, -3, 17, 7), LASER_COLOR),
            ((6, -1, 9, 4), LASER_CORE),
            ((10, 0, 6, 3), LASER_COLOR),
            ((-2, 4, 6, 9), (48, 58, 90)),
            ((-4, 11, 8, 3), (35, 43, 69)),
        )
        for (offset_x, offset_y, width, height), color in gun:
            pygame.draw.rect(
                screen,
                color,
                (
                    center_x + offset_x,
                    center_y + offset_y,
                    width,
                    height,
                ),
            )
        pygame.draw.rect(
            screen,
            LASER_CORE,
            (center_x + 13, center_y - 1, 3, 4),
        )

def draw_active_effects(
    screen,
    small_font,
    speed_remaining,
    shield_remaining,
    mouse_position=None,
):
    # TIME 표시와 겹치지 않도록 오른쪽 상단의 효과 영역에 표시합니다.
    effect_slots = (
        ("P", speed_remaining, "이동 속도 증가", pygame.Rect(500, 30, 38, 48)),
        ("B", shield_remaining, "접촉 피해 방지", pygame.Rect(555, 30, 38, 48)),
    )

    hovered_effect = None

    for item_type, remaining, description, slot_rect in effect_slots:
        if remaining <= 0:
            continue

        icon_rect = pygame.Rect(0, 0, 30, 30)
        icon_rect.center = (slot_rect.centerx, slot_rect.top + 15)
        draw_item(screen, item_type, icon_rect)

        timer_font = pygame.font.Font(None, 16)
        time_text = timer_font.render(f"{remaining:.1f}s", True, TEXT)
        screen.blit(
            time_text,
            (
                slot_rect.centerx - time_text.get_width() // 2,
                slot_rect.top + 31,
            ),
        )

        if mouse_position is not None and slot_rect.collidepoint(mouse_position):
            hovered_effect = description

    if hovered_effect is None:
        return

    tooltip_font = small_font
    tooltip_text = tooltip_font.render(hovered_effect, True, TEXT)
    padding = 8
    tooltip_rect = tooltip_text.get_rect()
    tooltip_rect.width += padding * 2
    tooltip_rect.height += padding * 2

    mouse_x, mouse_y = mouse_position
    tooltip_rect.topleft = (mouse_x + 14, mouse_y + 14)

    # 툴팁이 화면 밖으로 나가지 않도록 위치를 조정합니다.
    tooltip_rect.right = min(tooltip_rect.right, screen.get_width() - 6)
    tooltip_rect.bottom = min(tooltip_rect.bottom, screen.get_height() - 6)
    tooltip_rect.left = max(6, tooltip_rect.left)
    tooltip_rect.top = max(6, tooltip_rect.top)

    pygame.draw.rect(screen, (40, 38, 52), tooltip_rect, border_radius=5)
    pygame.draw.rect(screen, WALL_EDGE, tooltip_rect, width=1, border_radius=5)
    screen.blit(
        tooltip_text,
        (tooltip_rect.left + padding, tooltip_rect.top + padding),
    )

def draw_dungeon_gate(screen, rect):
    """출구 타일에 돌 아치와 쇠창살 던전 문을 그립니다."""
    # 문 바깥의 어두운 배경과 돌틀
    pygame.draw.rect(screen, (24, 42, 38), rect, border_radius=5)

    frame = rect.inflate(-4, -4)
    pygame.draw.rect(screen, (119, 104, 83), frame, border_radius=5)

    opening = frame.inflate(-6, -6)
    pygame.draw.rect(screen, (29, 34, 36), opening, border_radius=4)

    # 문 뒤에서 비치는 빛
    glow = opening.inflate(-8, -8)
    pygame.draw.rect(screen, (82, 91, 67), glow, border_radius=3)

    # 세로 쇠창살
    bar_width = max(1, rect.width // 16)
    bar_step = max(5, rect.width // 5)
    bar_x = opening.left + bar_step // 2

    while bar_x < opening.right - 2:
        pygame.draw.line(
            screen,
            (169, 169, 151),
            (bar_x, opening.top + 2),
            (bar_x, opening.bottom - 2),
            bar_width,
        )
        bar_x += bar_step

    # 가로 쇠창살
    pygame.draw.line(
        screen,
        (169, 169, 151),
        (opening.left + 2, opening.centery),
        (opening.right - 2, opening.centery),
        bar_width,
    )

    # 문틀 테두리
    pygame.draw.rect(
        screen,
        (205, 179, 126),
        frame,
        width=max(1, rect.width // 20),
        border_radius=5,
    )

def draw_dungeon(
    screen,
    title_font,
    small_font,
    room_rect,
    walls,
    escaped=False,
    hp=MAX_HP,
    game_over=False,
    stage_index=0,
    key_collected=False,
    laser_collected=False,
    speed_remaining=0.0,
    shield_remaining=0.0,
    message="",
    final_cleared=False,
    elapsed_time=0.0,
    mouse_position=None,
):
    screen.fill(BACKGROUND)

    title = title_font.render("Dungeon Escape", True, TEXT)
    screen.blit(title, (36, 12))
    draw_hearts(screen, small_font, hp)

    stage_text = small_font.render(
        f"STAGE {stage_index + 1} / {dungeon_map.get_stage_count()}",
        True,
        TEXT,
    )
    screen.blit(stage_text, (36, 54))
    status_x = 190
    key_text = small_font.render(
        "열쇠: 획득" if key_collected else "열쇠: 없음",
        True,
        KEY_COLOR if key_collected else MUTED_TEXT,
    )
    screen.blit(key_text, (status_x, 54))
    laser_text = small_font.render(
        "레이저: 보유" if laser_collected else "칼",
        True,
        LASER_COLOR if laser_collected else MUTED_TEXT,
    )
    screen.blit(laser_text, (320, 54))
    effect_parts = []
    if speed_remaining > 0:
        effect_parts.append(f"스피드 {speed_remaining:.1f}s")
    if shield_remaining > 0:
        effect_parts.append(f"보호막 {shield_remaining:.1f}s")
    timer_text = small_font.render(
        f"TIME {format_clear_time(elapsed_time)}",
        True,
        TEXT,
    )
    screen.blit(timer_text, (650, 54))

    pygame.draw.rect(screen, WALL, room_rect, border_radius=8)
    pygame.draw.rect(screen, WALL_EDGE, room_rect, width=3, border_radius=8)
    floor_rect = room_rect.inflate(-18, -18)
    pygame.draw.rect(screen, FLOOR, floor_rect)

    stage_map = dungeon_map.get_stage_map(stage_index)
    for row, line in enumerate(stage_map):
        for column, tile in enumerate(line):
            tile_rect = dungeon_map.tile_rect(
                column,
                row,
                floor_rect,
                stage_index,
            )
            if tile == "#":
                pygame.draw.rect(screen, WALL, tile_rect)
                pygame.draw.rect(screen, WALL_EDGE, tile_rect, width=2)
            else:
                pygame.draw.rect(screen, FLOOR, tile_rect)
                pygame.draw.rect(screen, FLOOR_LINE, tile_rect, width=1)

    _, exit_rect = dungeon_map.get_special_tiles(floor_rect, stage_index)

    # 출구 타일 안에 던전 대문 그리기
    frame = exit_rect.inflate(-2, -2)
    pygame.draw.rect(screen, (112, 91, 68), frame)

    opening = frame.inflate(-6, -5)
    pygame.draw.rect(screen, (27, 24, 23), opening)

    door = opening.inflate(-3, -2)
    pygame.draw.rect(screen, (91, 58, 39), door)

    # 나무 문짝의 세로 판자
    pygame.draw.line(
        screen,
        (139, 91, 53),
        (door.left + door.width // 3, door.top + 1),
        (door.left + door.width // 3, door.bottom - 1),
        2,
    )
    pygame.draw.line(
        screen,
        (62, 43, 34),
        (door.left + 2 * door.width // 3, door.top + 1),
        (door.left + 2 * door.width // 3, door.bottom - 1),
        2,
    )

    # 문을 가로지르는 금속 띠와 손잡이
    pygame.draw.line(
        screen,
        (163, 151, 125),
        (door.left + 1, door.centery),
        (door.right - 1, door.centery),
        2,
    )
    pygame.draw.circle(
        screen,
        (235, 194, 91),
        (door.right - 4, door.centery + 2),
        2,
    )

    # 돌 문틀 테두리
    pygame.draw.rect(screen, (190, 160, 111), frame, width=2)

    for torch_x in (room_rect.left + 25, room_rect.right - 25):
        torch_y = room_rect.top + 25
        pygame.draw.circle(screen, (107, 73, 43), (torch_x, torch_y), 10)
        pygame.draw.circle(screen, (242, 173, 82), (torch_x, torch_y), 5)

    controls = small_font.render(
        "이동: WASD / 방향키     공격: SPACE     재시작: R     종료: ESC",
        True,
        TEXT,
    )
    screen.blit(
        controls,
        (
            (screen.get_width() - controls.get_width()) // 2,
            screen.get_height() - controls.get_height() - 6,
        ),
    )

    if final_cleared:
        success = title_font.render("ALL STAGE CLEAR!", True, SUCCESS_TEXT)
        time_label = small_font.render(
            f"CLEAR TIME: {format_clear_time(elapsed_time)}",
            True,
            TEXT,
        )
        panel = success.get_rect(center=(SCREEN_WIDTH // 2, 45))
        pygame.draw.rect(
            screen,
            (24, 50, 44),
            panel.inflate(24, 54),
            border_radius=8,
        )
        screen.blit(success, panel)
        screen.blit(
            time_label,
            (
                SCREEN_WIDTH // 2 - time_label.get_width() // 2,
                panel.bottom + 8,
            ),
        )
    elif escaped:
        success = title_font.render("탈출 성공!", True, SUCCESS_TEXT)
        panel = success.get_rect(center=(SCREEN_WIDTH // 2, 40))
        pygame.draw.rect(
            screen,
            (24, 50, 44),
            panel.inflate(24, 14),
            border_radius=8,
        )
        screen.blit(success, panel)
    elif game_over:
        message = title_font.render("게임 오버", True, SUCCESS_TEXT)
        panel = message.get_rect(center=(SCREEN_WIDTH // 2, 40))
        pygame.draw.rect(screen, (50, 24, 24), panel.inflate(24, 14), border_radius=8)
        screen.blit(message, panel)

    if message:
        message_surface = small_font.render(message, True, SUCCESS_TEXT)
        panel = message_surface.get_rect(center=(SCREEN_WIDTH // 2, 58))
        pygame.draw.rect(
            screen,
            (40, 38, 52),
            panel.inflate(18, 10),
            border_radius=6,
        )
        screen.blit(message_surface, panel)


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Dungeon Escape")
    clock = pygame.time.Clock()
    touch_input = touch_controls.TouchControls(screen.get_size())

    title_font = pygame.font.SysFont("malgungothic", 40)
    small_font = pygame.font.SysFont("malgungothic", 23)
    room_rect = pygame.Rect(36, 82, 728, 446)
    floor_rect = room_rect.inflate(-18, -18)
    player = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
    combat_system = combat.CombatSystem()
    monsters = []
    stage_index = 0
    key_collected = False
    laser_collected = False
    speed_remaining = 0.0
    laser_cooldown = 0.0
    message = ""
    message_remaining = 0.0
    final_cleared = False
    projectiles = []
    elapsed_time = 0.0
    final_clear_time = 0.0
    player_position = pygame.Vector2()
    start_rect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
    exit_rect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
    walls = []
    key_rects = []
    item_rects = {}

    def load_stage():
        nonlocal key_collected
        nonlocal start_rect, exit_rect, walls, key_rects, item_rects
        start_rect, exit_rect = dungeon_map.get_special_tiles(
            floor_rect,
            stage_index,
        )
        walls = dungeon_map.get_wall_rects(floor_rect, stage_index)
        object_rects = dungeon_map.get_object_rects(floor_rect, stage_index)
        key_rects = list(object_rects.get("K", []))
        item_rects = {
            item_type: list(rects)
            for item_type, rects in object_rects.items()
            if item_type != "K"
        }
        player.center = start_rect.center
        player_position.update(player.center)
        key_collected = False

    load_stage()

    facing_left = False
    walking = False
    walk_animation_time = 0.0
    attack_time_remaining = 0.0
    attack_hitstop_remaining = 0.0
    attack_hitstop_applied = False
    attack_direction = combat_system.facing.copy()
    sword_trail_remaining = 0.0
    sword_trail_direction = combat_system.facing.copy()

    running = True
    while running:
        delta_time = clock.tick(FPS) / 1000
        if not final_cleared and not combat_system.game_over:
            elapsed_time += delta_time
        attack_requested = False
        walking = False
        message_remaining = max(0.0, message_remaining - delta_time)
        if message_remaining <= 0:
            message = ""
        laser_cooldown = max(0.0, laser_cooldown - delta_time)
        speed_remaining = max(0.0, speed_remaining - delta_time)
        (
            attack_time_remaining,
            attack_hitstop_remaining,
            attack_hitstop_applied,
        ) = advance_attack_animation(
            delta_time,
            attack_time_remaining,
            attack_hitstop_remaining,
            attack_hitstop_applied,
        )
        sword_trail_remaining = max(0.0, sword_trail_remaining - delta_time)

        for event in pygame.event.get():
            if touch_input.handle_event(event):
                attack_requested = True

            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                stage_index = 0
                final_cleared = False
                elapsed_time = 0.0
                final_clear_time = 0.0
                laser_collected = False
                speed_remaining = 0.0
                combat_system.shield_remaining = 0.0
                combat_system.reset(monsters)
                reset_game(player, player_position, start_rect)
                load_stage()
                projectiles = []
                facing_left = False
                walk_animation_time = 0.0
                attack_time_remaining = 0.0
                attack_hitstop_remaining = 0.0
                attack_hitstop_applied = False
                sword_trail_remaining = 0.0
                message = "게임 재시작"
                message_remaining = 2.0
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                attack_requested = True

        keys = pygame.key.get_pressed()
        combat_system.update(delta_time)
        if not final_cleared and not combat_system.game_over:
            direction = get_movement_direction(keys) + touch_input.direction
            if direction.length_squared() > 1:
                direction.normalize_ip()
            combat_system.face_direction(direction)
            facing_left = update_sprite_facing(facing_left, direction)
            previous_center = player.center
            move_player(
                player,
                player_position,
                direction,
                delta_time,
                floor_rect,
                walls,
                PLAYER_SPEED * (1.6 if speed_remaining > 0 else 1.0),
            )
            walking = player.center != previous_center
            if walking:
                walk_animation_time += delta_time
            else:
                walk_animation_time = 0.0
            if attack_requested:
                if laser_collected:
                    if laser_cooldown <= 0:
                        projectile_position = pygame.Vector2(player.center)
                        projectiles.append(
                            LaserProjectile(
                                projectile_position,
                                combat_system.facing,
                            )
                        )
                        laser_cooldown = LASER_COOLDOWN
                elif combat_system.attack(player, monsters):
                    attack_time_remaining = ATTACK_ANIMATION_DURATION
                    attack_hitstop_remaining = 0.0
                    attack_hitstop_applied = False
                    attack_direction = combat_system.facing.copy()
                    sword_trail_remaining = SWORD_TRAIL_DURATION
                    sword_trail_direction = combat_system.facing.copy()
            combat_system.take_contact_damage(player, monsters)

            for key_rect in list(key_rects):
                if player.colliderect(key_rect):
                    key_rects.remove(key_rect)
                    key_collected = True
                    message = "열쇠 획득!"
                    message_remaining = 2.0

            for item_type in list(item_rects):
                for item_rect in list(item_rects[item_type]):
                    if not player.colliderect(item_rect):
                        continue
                    item_rects[item_type].remove(item_rect)
                    if item_type == "H":
                        if combat_system.heal(1):
                            message = "하트 회복!"
                        else:
                            message = "체력 최대"
                        message_remaining = 2.0
                    elif item_type == "P":
                        speed_remaining = SPEED_DURATION
                        message = "스피드 아이템 획득!"
                        message_remaining = 2.0
                    elif item_type == "B":
                        combat_system.activate_shield(SHIELD_DURATION)
                        message = "보호막 활성화!"
                        message_remaining = 2.0
                    elif item_type == "G":
                        laser_collected = True
                        message = "레이저 건 획득!"
                        message_remaining = 2.5

            if player.colliderect(exit_rect):
                if not key_collected:
                    if message != "열쇠가 필요합니다!" or message_remaining <= 0:
                        message = "열쇠가 필요합니다!"
                        message_remaining = 2.0
                elif stage_index < dungeon_map.get_stage_count() - 1:
                    stage_index += 1
                    projectiles = []
                    load_stage()
                    reset_game(player, player_position, start_rect)
                    message = f"STAGE {stage_index + 1}"
                    message_remaining = 2.0
                else:
                    final_cleared = True
                    final_clear_time = elapsed_time
        else:
            walk_animation_time = 0.0

        for projectile in projectiles:
            projectile.update(delta_time, walls)
            for monster in monsters:
                if projectile.collides_with(monster.rect):
                    projectile.active = False
                    monster.take_damage(combat.ATTACK_DAMAGE)
        projectiles = [projectile for projectile in projectiles if projectile.active]

        draw_dungeon(
            screen,
            title_font,
            small_font,
            room_rect,
            walls,
            False,
            combat_system.hp,
            combat_system.game_over,
            stage_index,
            key_collected,
            laser_collected,
            speed_remaining,
            combat_system.shield_remaining,
            message,
            final_cleared,
            final_clear_time if final_cleared else elapsed_time,
            mouse_position=pygame.mouse.get_pos(),
        )
        for key_rect in key_rects:
            draw_key(screen, key_rect)
        for item_type, rects in item_rects.items():
            for item_rect in rects:
                draw_item(screen, item_type, item_rect)
        for projectile in projectiles:
            projectile.draw(screen)
        if combat_system.shield_remaining > 0:
            pygame.draw.circle(
                screen,
                SHIELD_COLOR,
                player.center,
                20,
                3,
            )
        draw_adventurer(
            screen,
            player,
            facing_left,
            walking,
            walk_animation_time,
            attack_direction,
            attack_time_remaining,
        )
        draw_sword_energy(
            screen,
            player,
            sword_trail_direction,
            sword_trail_remaining,
        )
        touch_input.draw(screen)
        draw_active_effects(
            screen,
            small_font,
            speed_remaining,
            combat_system.shield_remaining,
            pygame.mouse.get_pos(),
        )

        touch_input.draw(screen)  # touch_input을 사용하는 경우 유지하세요.
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
