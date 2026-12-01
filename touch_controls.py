import sys

import pygame


INTRO_FADE_DURATION_MS = 3000
CLEAR_TITLE = "ALL STAGE CLEAR!"


def _ornament_text(text, font, color):
    """Draw bold fantasy lettering with a raised edge, gold fill, moss, and cracks."""
    glyph = font.render(text, True, (255, 255, 255))
    pad = max(9, glyph.get_height() // 4)
    canvas = pygame.Surface((glyph.get_width() + pad * 2, glyph.get_height() + pad * 2), pygame.SRCALPHA)
    rect = glyph.get_rect(topleft=(pad, pad))

    def tinted_glyph(tint):
        layer = glyph.copy()
        layer.fill(tint, special_flags=pygame.BLEND_RGBA_MULT)
        return layer

    canvas.blit(tinted_glyph((10, 8, 12, 230)), rect.move(5, 7))
    canvas.blit(tinted_glyph((43, 30, 35, 255)), rect.move(3, 4))
    canvas.blit(tinted_glyph((55, 91, 56, 255)), rect.move(-2, -2))

    fill = pygame.Surface(glyph.get_size(), pygame.SRCALPHA)
    height = max(1, glyph.get_height())
    for y in range(height):
        t = y / height
        shade = (round(255 - 50 * t), round(232 - 54 * t), round(168 - 50 * t), 255)
        pygame.draw.line(fill, shade, (0, y), (glyph.get_width(), y))
    fill.blit(glyph, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    canvas.blit(fill, rect)

    # Deterministic decorative moss flecks and small stone-like cracks.
    seed = sum(map(ord, text))
    for i in range(max(4, glyph.get_width() // 30)):
        x = (seed * (i + 7) + i * 37) % max(1, glyph.get_width())
        y = (seed * (i + 3) + i * 13) % max(1, height // 2)
        if glyph.get_at((x, y)).a:
            pygame.draw.circle(canvas, (102, 151, 77, 255), (pad + x, pad + y), 1 + i % 2)
    for i in range(max(2, glyph.get_width() // 160)):
        x = (seed * (i + 11) + 71) % max(1, glyph.get_width())
        y = (seed * (i + 5) + 29) % height
        pygame.draw.line(canvas, (89, 61, 43, 230), (pad + x, pad + y), (pad + x + 4, pad + y + 7), 1)
    return canvas


class _ClearTitleFont:
    """Decorate only the existing all-stages-clear title in main.py."""

    def __init__(self, font):
        self._font = font

    def render(self, text, antialias, color, background=None):
        if text == CLEAR_TITLE:
            return _ornament_text("DUNGEON CLEAR", self._font, color)
        if background is None:
            return self._font.render(text, antialias, color)
        return self._font.render(text, antialias, color, background)

    def __getattr__(self, name):
        return getattr(self._font, name)


_original_sysfont = pygame.font.SysFont


def _styled_sysfont(name, size, bold=False, italic=False):
    font = _original_sysfont(name, size, bold=bold, italic=italic)
    if name == "malgungothic" and size == 36:
        return _ClearTitleFont(font)
    return font


pygame.font.SysFont = _styled_sysfont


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

    def draw_intro(self, screen):
        screen.fill((7, 8, 11))
        width, height = screen.get_size()
        elapsed = max(0, pygame.time.get_ticks() - self.intro_started_at)
        progress = min(1.0, elapsed / INTRO_FADE_DURATION_MS)
        alpha = round(255 * progress)

        title_font = pygame.font.SysFont("georgia,serif", max(34, min(64, width // 12)),
                                         bold=True, italic=True)
        title = _ornament_text("DUNGEON ESCAPE", title_font, (255, 242, 220))
        title.set_alpha(alpha)
        screen.blit(title, title.get_rect(center=(width // 2, height // 2 - 60)))

        if progress >= 1.0:
            button_width = min(310, width - 48)
            self.start_button_rect = pygame.Rect(0, 0, button_width, 68)
            self.start_button_rect.center = (width // 2, height // 2 + 55)
            pygame.draw.rect(screen, (37, 57, 43), self.start_button_rect, border_radius=18)
            pygame.draw.rect(screen, (165, 190, 123), self.start_button_rect, 3, border_radius=18)
            pygame.draw.rect(screen, (83, 111, 76), self.start_button_rect.inflate(-10, -10),
                             1, border_radius=13)
            label_font = pygame.font.SysFont("malgungothic", 28, bold=True)
            label = label_font.render("게임 시작", True, (255, 238, 195))
            screen.blit(label, label.get_rect(center=self.start_button_rect.center))
        else:
            self.start_button_rect = pygame.Rect(0, 0, 1, 1)
        pygame.display.flip()

    def handle_intro_event(self, event):
        """Return True only when the fully revealed start button is pressed."""
        if not self.intro_active or pygame.time.get_ticks() - self.intro_started_at < INTRO_FADE_DURATION_MS:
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
        return event.x * screen_size[0], event.y * screen_size[1]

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
