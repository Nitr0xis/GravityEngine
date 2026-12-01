# GravityEngine — N-body gravitational simulator
# Copyright (C) 2026 Nils DONTOT
# Contact: nils.dontot.pro@gmail.com
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

from core import state
import pygame
from typing import Optional
from rendering.color import Color
from core.i18n import translate


class Utils:
    """
    Utility class providing helper functions for calculations and rendering.
    
    All methods are static utility functions that don't require instance state.
    """
    @staticmethod
    def heaviest() -> Optional[tuple]:
        """
        Find the heaviest body in the simulation.
        
        Returns:
            Tuple of (body_id, mass) if bodies exist, None otherwise
        """
        circles_mass = []

        if len(state.circles) != 0:
            # Collect all body masses
            for circle in state.circles:
                circles_mass.append(circle.mass)

            # Find index of maximum mass
            index = circles_mass.index(max(circles_mass))
            circle_id = state.circles[index].number

            return circle_id, max(circles_mass)
        else:
            return None

    @staticmethod
    def oldest() -> Optional[tuple]:
        """
        Find the oldest body in the simulation.
        
        Returns:
            Tuple of (body_id, age) if bodies exist, None otherwise
        """
        circles_age = []

        if len(state.circles) != 0:
            # Collect all body ages
            for circle in state.circles:
                circles_age.append(circle.age)

            # Find index of maximum age
            index = circles_age.index(max(circles_age))
            circle_id = state.circles[index].number

            return circle_id, max(circles_age)
        else:
            return None

    @staticmethod
    def mass_sum() -> float:
        """
        Calculate total mass of all bodies in the simulation.
        
        Returns:
            Sum of all body masses
        """
        total = 0.0
        for circle in state.circles:
            total += float(circle.mass)
        return total

    @staticmethod
    def draw_line(color: tuple[int, int, int] | tuple[int, int, int, int] = (255, 255, 255),
                  start_pos: tuple[float, float] = (0, 0),
                  end_pos: tuple[float, float] = (0, 0),
                  width: int = 1):
        """
        Draw a line on the screen.
        
        Args:
            color: RGB or RGBA color tuple
            start_pos: Starting position (x, y)
            end_pos: Ending position (x, y)
            width: Line width in pixels
        """
        pygame.draw.line(state.engine.screen, color, start_pos, end_pos, width)
    
    _text_rects: list[pygame.Rect] = []

    @staticmethod
    def begin_text_frame() -> None:
        """Clear rendered text bounds before drawing a new frame."""
        Utils._text_rects.clear()

    @staticmethod
    def reserve_text_rect(rect: pygame.Rect) -> bool:
        """Reserve a text region only when it does not overlap another one."""
        if any(rect.colliderect(occupied) for occupied in Utils._text_rects):
            return False
        Utils._text_rects.append(rect.copy())
        return True

    @staticmethod
    def find_text_block_offset(
        rows: list[tuple[str, int]], x: int, y: int,
        extra_rects: tuple[pygame.Rect, ...] = (),
    ) -> int:
        """Find a downward offset that keeps a group of text rows together."""
        engine = state.engine
        screen = engine.screen
        font = engine.font
        line_height = max(font.get_linesize(), 1)
        line_step = engine.txt_gap + engine.txt_size
        rects = []
        for text, line in rows:
            lines = Utils._wrap_text(
                translate(text), font, screen.get_width()
            )
            width = max((font.size(item)[0] for item in lines), default=0)
            height = line_height * len(lines)
            top = max(
                0,
                min(
                    y + line * line_step,
                    screen.get_height() - height,
                ),
            )
            rects.append(pygame.Rect(x, top, width, height))
        rects.extend(rect.copy() for rect in extra_rects)

        if not rects:
            return 0
        screen_height = screen.get_height()
        max_offset = max(
            0,
            screen_height - max(rect.bottom for rect in rects),
        )
        for offset in range(0, max_offset + 1, max(line_step, 1)):
            if all(
                not shifted.colliderect(occupied)
                for rect in rects
                for shifted in (rect.move(0, offset),)
                for occupied in Utils._text_rects
            ):
                return offset
        return 0

    @staticmethod
    def _wrap_text(text: str, font, max_width: int) -> list[str]:
        lines: list[str] = []
        current = ""
        for word in text.split():
            parts = [word]
            if font.size(word)[0] > max_width:
                parts = []
                part = ""
                for character in word:
                    if part and font.size(part + character)[0] > max_width:
                        parts.append(part)
                        part = character
                    else:
                        part += character
                if part:
                    parts.append(part)

            for part in parts:
                candidate = f"{current} {part}".strip()
                if current and font.size(candidate)[0] > max_width:
                    lines.append(current)
                    current = part
                else:
                    current = candidate
        if current or not lines:
            lines.append(current)
        return lines

    @staticmethod
    def write_screen(text: str = "[text]",
              dest: tuple[int, int] = (0, 0),
              color: tuple[int, int, int] = Color(255, 255, 255),
              line: int = 0, font=None,
              avoid_overlaps: bool = True) -> Optional[pygame.Rect]:
        """
        Render and display text on the screen.
        
        Args:
            text: Text string to display
            dest: Base position (x, y) for text
            color: RGB color tuple
            line: Line offset for vertical spacing (0 = first line)
        
        Returns:
            Pygame Rect object representing the text area, or None on error
        """
        screen = state.engine.screen
        font = font or state.engine.font
        text = translate(text)
        max_width = screen.get_width()
        lines = Utils._wrap_text(text, font, max_width)
        line_height = max(font.get_linesize(), 1)
        max_lines = max(screen.get_height() // line_height, 1)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            last = lines[-1]
            while last and font.size(last + "...")[0] > max_width:
                last = last[:-1]
            lines[-1] = last + "..."

        width = max((font.size(item)[0] for item in lines), default=0)
        height = line_height * len(lines)
        x = max(0, min(int(dest[0]), screen.get_width() - width))
        preferred_y = int(
            dest[1] + line * (state.engine.txt_gap + state.engine.txt_size)
        )
        preferred_y = max(0, min(preferred_y, screen.get_height() - height))
        if not avoid_overlaps:
            rect = pygame.Rect(x, preferred_y, width, height)
            for index, value in enumerate(lines):
                if value:
                    rendered = font.render(value, True, color)
                    screen.blit(rendered, (x, preferred_y + index * line_height))
            Utils._text_rects.append(rect.copy())
            return rect

        step = line_height + 1
        candidates = list(range(preferred_y, screen.get_height() - height + 1, step))
        candidates.extend(range(preferred_y - step, -1, -step))

        for y in candidates:
            rect = pygame.Rect(x, y, width, height)
            if any(rect.colliderect(occupied) for occupied in Utils._text_rects):
                continue
            for index, value in enumerate(lines):
                if value:
                    rendered = font.render(value, True, color)
                    screen.blit(rendered, (x, y + index * line_height))
            Utils.reserve_text_rect(rect)
            return rect
        return None

    @staticmethod
    def average(l: list[float] | tuple[float] | set[float]) -> float:
        """
        Calculate arithmetic mean of a sequence of numbers.
        
        Args:
            l: Sequence of numbers (list, tuple, or set)
        
        Returns:
            Average value, or 0 if sequence is empty
        """
        return sum(l) / len(l) if len(l) > 0 else 0
