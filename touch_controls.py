import math
import sys

import pygame


INTRO_DURATION_MS = 2000
_intro_shown = False


def _draw_pixel_title(screen):
    """Show a brief, pixelated black title card before gameplay begins."""
    screen.fill((0, 0, 0))
    width, height = screen.get_size()
    base_size = max(24, min(42, width // 18))
    font = pygame.font.SysFont("couriernew", base_size, bold=True)
    title = font.render("DUNGEON ESCAPE", False, (236, 222, 220))

    # Render small and scale with nearest-neighbour filtering to mimic pixel lettering.
    pixel_scale = 3
    pixel_title = pygame.transform.scale(
        title,
        (max(1, title.get_width() // pixel_scale), max(1, title.get_height() // pixel_scale)),
    )
    pixel_title = pygame.transform.scale(
        pixel_title,
        (pixel_title.get_width() * pixel_scale, pixel_title.get_height() * pixel_scale),
    )
    title_rect = pixel_title.get_rect(center=(width // 2, height // 2))

    shadow = pixel_title.copy()
    shadow.fill((73, 52, 72, 255), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(shadow, title_rect.move(4, 5))
    screen.blit(pixel_title, title_rect)
    pygame.display.flip()


def _show_intro_once(screen):
    global _intro_shown
    if _intro_shown:
        return
    _intro_shown = True
    _draw_pixel_title(screen)
    clock = pygame.time.Clock()
    started_at = pygame.time.get_ticks()
    close_requested = False
    while pygame.time.get_ticks() - started_at < INTRO_DURATION_MS:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                close_requested = True
        if close_requested:
            # Keep the close event for the normal game loop to handle immediately.
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            break
        clock.tick(60)


class TouchControls:
    """화면 왼쪽의 자유 이동 조이스틱과 오른쪽의 공격 버튼."""

    def __init__(self, screen_size, visible=None):
        self.screen_size = tuple(screen_size)
        self.visible = sys.platform == "android" if visible is None else visible
        self._active_pointers = {}
        self._joystick_pointer = None
        self._joystick_direction = pygame.Vector2()
        self._attack_requested = False
        _show_intro_once(pygame.display.get_surface())

    def resize(self, screen_size):
        self.screen_size = tuple(screen_size)

    def _layout(self):
        width, height = self.screen_size
        scale = max(0.65, min(width / 800, height / 600))

        joystick_center = (round(85 * scale), round(height - 112 * scale))
        joystick_radius = round(54 * scale)
        attack_center = (round(width - 85 * scale), round(height - 112 * scale))
        attack_radius = round(42 * scale)

        return (
            joystick_center,
            joystick_radius,
            attack_center,
            attack_radius,
            scale,
        )

    def _update_joystick(self, position):
        center, radius, _, _, _ = self._layout()
        offset = pygame.Vector2(position) - pygame.Vector2(center)

        if offset.length() > radius:
            offset.scale_to_length(radius)

        direction = offset / radius
        if direction.length() < 0.12:
            direction.update(0, 0)

        self._joystick_direction = direction

    def _pointer_down(self, pointer_id, position):
        joystick_center, joystick_radius, attack_center, attack_radius, _ = (
            self._layout()
        )
        point = pygame.Vector2(position)

        if point.distance_to(joystick_center) <= joystick_radius * 1.35:
            self.visible = True
            self._joystick_pointer = pointer_id
            self._active_pointers[pointer_id] = "joystick"
            self._update_joystick(position)
            return

        if point.distance_to(attack_center) <= attack_radius * 1.5:
            self.visible = True
            self._active_pointers[pointer_id] = "attack"
            self._attack_requested = True

    def _pointer_motion(self, pointer_id, position):
        if self._active_pointers.get(pointer_id) == "joystick":
            self._update_joystick(position)

    def _pointer_up(self, pointer_id):
        pointer_type = self._active_pointers.pop(pointer_id, None)
        if pointer_type == "joystick" and self._joystick_pointer == pointer_id:
            self._joystick_pointer = None
            self._joystick_direction.update(0, 0)

    @staticmethod
    def _finger_position(event, screen_size):
        width, height = screen_size
        return event.x * width, event.y * height

    def handle_event(self, event):
        """입력을 처리하고, 이번 이벤트에서 공격이 눌렸으면 True를 반환."""
        attack_was_requested = False

        if event.type == pygame.FINGERDOWN:
            pointer_id = ("finger", event.finger_id)
            position = self._finger_position(event, self.screen_size)
            self._pointer_down(pointer_id, position)

        elif event.type == pygame.FINGERMOTION:
            pointer_id = ("finger", event.finger_id)
            position = self._finger_position(event, self.screen_size)
            self._pointer_motion(pointer_id, position)

        elif event.type == pygame.FINGERUP:
            pointer_id = ("finger", event.finger_id)
            self._pointer_up(pointer_id)

        # 데스크톱에서 마우스로 터치 조작을 시험할 수 있게 지원합니다.
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pointer_id = ("mouse", 1)
            self._pointer_down(pointer_id, event.pos)
            attack_was_requested = self._attack_requested
            self._attack_requested = False

        elif event.type == pygame.MOUSEMOTION:
            pointer_id = ("mouse", 1)
            if pointer_id in self._active_pointers:
                self._pointer_motion(pointer_id, event.pos)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._pointer_up(("mouse", 1))

        if event.type in (pygame.FINGERDOWN, pygame.MOUSEBUTTONDOWN):
            attack_was_requested = attack_was_requested or self._attack_requested
            self._attack_requested = False

        return attack_was_requested

    @property
    def direction(self):
        return self._joystick_direction.copy()

    def draw(self, screen):
        if not self.visible:
            return

        joystick_center, joystick_radius, attack_center, attack_radius, scale = (
            self._layout()
        )
        knob_radius = round(25 * scale)
        knob_offset = self._joystick_direction * (joystick_radius * 0.58)
        knob_center = (
            round(joystick_center[0] + knob_offset.x),
            round(joystick_center[1] + knob_offset.y),
        )

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        pygame.draw.circle(
            overlay,
            (225, 230, 240, 75),
            joystick_center,
            joystick_radius,
        )
        pygame.draw.circle(
            overlay,
            (225, 230, 240, 150),
            joystick_center,
            joystick_radius,
            max(2, round(3 * scale)),
        )
        pygame.draw.circle(
            overlay,
            (225, 230, 240, 145),
            knob_center,
            knob_radius,
        )

        pygame.draw.circle(
            overlay,
            (235, 82, 82, 130),
            attack_center,
            attack_radius,
        )
        pygame.draw.circle(
            overlay,
            (255, 220, 220, 210),
            attack_center,
            attack_radius,
            max(2, round(3 * scale)),
        )

        label_font = pygame.font.Font(None, max(18, round(25 * scale)))
        attack_label = label_font.render("ATK", True, (255, 255, 255))
        overlay.blit(attack_label, attack_label.get_rect(center=attack_center))

        screen.blit(overlay, (0, 0))
