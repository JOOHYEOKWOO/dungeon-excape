import math
import sys

import pygame


INTRO_FADE_DURATION_MS = 3000
PIXEL_SCALE = 3


class TouchControls:
    """화면 왼쪽의 자유 이동 조이스틱과 오른쪽의 공격 버튼."""

    def __init__(self, screen_size, visible=None):
        self.screen_size = tuple(screen_size)
        self.visible = sys.platform == "android" if visible is None else visible
        self._active_pointers = {}
        self._joystick_pointer = None
        self._joystick_direction = pygame.Vector2()
        self._attack_requested = False
        self.intro_active = True
        self.intro_started_at = pygame.time.get_ticks()
        self.start_button_rect = pygame.Rect(0, 0, 1, 1)

    def resize(self, screen_size):
        self.screen_size = tuple(screen_size)

    @staticmethod
    def _pixelated_text(text, font, color, scale=PIXEL_SCALE):
        rendered = font.render(text, False, color)
        small_size = (max(1, rendered.get_width() // scale),
                      max(1, rendered.get_height() // scale))
        small = pygame.transform.scale(rendered, small_size)
        return pygame.transform.scale(small, (small_size[0] * scale, small_size[1] * scale))

    def draw_intro(self, screen):
        """Draw title animation and a start button; no gameplay runs until clicked."""
        screen.fill((0, 0, 0))
        width, height = screen.get_size()
        elapsed = max(0, pygame.time.get_ticks() - self.intro_started_at)
        progress = min(1.0, elapsed / INTRO_FADE_DURATION_MS)
        alpha = round(255 * progress)

        title_font = pygame.font.SysFont("couriernew", max(24, min(52, width // 15)), bold=True)
        title_surface = self._pixelated_text("DUNGEON ESCAPE", title_font, (255, 242, 238))
        title_surface.set_alpha(alpha)
        title_rect = title_surface.get_rect(center=(width // 2, height // 2 - 55))
        shadow = title_surface.copy()
        shadow.fill((91, 55, 87, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(shadow, title_rect.move(4, 5))
        screen.blit(title_surface, title_rect)

        if progress >= 1.0:
            button_width = min(300, width - 48)
            self.start_button_rect = pygame.Rect(0, 0, button_width, 62)
            self.start_button_rect.center = (width // 2, height // 2 + 55)
            pygame.draw.rect(screen, (99, 63, 100), self.start_button_rect, border_radius=4)
            pygame.draw.rect(screen, (230, 199, 166), self.start_button_rect, 3, border_radius=4)
            button_font = pygame.font.SysFont("couriernew", 24, bold=True)
            label = self._pixelated_text("GAME START", button_font, (255, 244, 220), scale=2)
            screen.blit(label, label.get_rect(center=self.start_button_rect.center))
        else:
            self.start_button_rect = pygame.Rect(0, 0, 1, 1)

        pygame.display.flip()

    def handle_intro_event(self, event):
        """Return True only when the fully revealed start button is pressed."""
        if not self.intro_active:
            return False
        elapsed = pygame.time.get_ticks() - self.intro_started_at
        if elapsed < INTRO_FADE_DURATION_MS:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.start_button_rect.collidepoint(event.pos):
                self.intro_active = False
                return True
        if event.type == pygame.FINGERDOWN:
            position = (event.x * self.screen_size[0], event.y * self.screen_size[1])
            if self.start_button_rect.collidepoint(position):
                self.intro_active = False
                return True
        return False

    def _layout(self):
        width, height = self.screen_size
        scale = max(0.65, min(width / 800, height / 600))
        joystick_center = (round(85 * scale), round(height - 112 * scale))
        joystick_radius = round(54 * scale)
        attack_center = (round(width - 85 * scale), round(height - 112 * scale))
        attack_radius = round(42 * scale)
        return joystick_center, joystick_radius, attack_center, attack_radius, scale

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
        joystick_center, joystick_radius, attack_center, attack_radius, _ = self._layout()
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
        if self.intro_active:
            return False
        attack_was_requested = False
        if event.type == pygame.FINGERDOWN:
            pointer_id = ("finger", event.finger_id)
            self._pointer_down(pointer_id, self._finger_position(event, self.screen_size))
        elif event.type == pygame.FINGERMOTION:
            pointer_id = ("finger", event.finger_id)
            self._pointer_motion(pointer_id, self._finger_position(event, self.screen_size))
        elif event.type == pygame.FINGERUP:
            self._pointer_up(("finger", event.finger_id))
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
        if not self.visible or self.intro_active:
            return
        joystick_center, joystick_radius, attack_center, attack_radius, scale = self._layout()
        knob_radius = round(25 * scale)
        knob_offset = self._joystick_direction * (joystick_radius * 0.58)
        knob_center = (round(joystick_center[0] + knob_offset.x),
                       round(joystick_center[1] + knob_offset.y))
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        pygame.draw.circle(overlay, (225, 230, 240, 75), joystick_center, joystick_radius)
        pygame.draw.circle(overlay, (225, 230, 240, 150), joystick_center, joystick_radius,
                           max(2, round(3 * scale)))
        pygame.draw.circle(overlay, (225, 230, 240, 145), knob_center, knob_radius)
        pygame.draw.circle(overlay, (235, 82, 82, 130), attack_center, attack_radius)
        pygame.draw.circle(overlay, (255, 220, 220, 210), attack_center, attack_radius,
                           max(2, round(3 * scale)))
        label_font = pygame.font.Font(None, max(18, round(25 * scale)))
        attack_label = label_font.render("ATK", True, (255, 255, 255))
        overlay.blit(attack_label, attack_label.get_rect(center=attack_center))
        screen.blit(overlay, (0, 0))
