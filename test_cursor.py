"""Headless regression for the cursor painted over the physics canvas."""

import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')

import pygame
from physics import PhysicsGame


class CursorTest(unittest.TestCase):

    def setUp(self):
        driver = patch.dict(os.environ, {'SDL_VIDEODRIVER': 'dummy'})
        driver.start()
        self.addCleanup(driver.stop)
        pygame.display.init()
        self.addCleanup(pygame.display.quit)
        pygame.display.set_mode((320, 240), pygame.RESIZABLE)

    def draw_frame(self, events=()):
        activity = SimpleNamespace(clear_all=Mock(), clear_trace=Mock())
        game = PhysicsGame(activity)
        game.canvas = Mock()
        game.currentTool = Mock()

        # The headless SDL driver cannot install platform cursor images.
        # Keep rendering, simulation and the Pygame event queue real.
        with patch('physics.Gtk.events_pending', return_value=False), \
                patch('pygame.mouse.set_cursor') as set_cursor, \
                patch('pygame.mouse.get_pos', return_value=(50, 50)), \
                patch('pygame.image.load', wraps=pygame.image.load) as load, \
                patch('pygame.display.flip') as flip:
            def stop_after_frame():
                game.running = False

            flip.side_effect = stop_after_frame
            pygame.event.clear()
            for event in events:
                pygame.event.post(event)
            game.run()

        return game, set_cursor, load

    def test_cursor_is_not_painted_into_the_game_surface(self):
        game, _, _ = self.draw_frame()
        region = game.screen.subsurface((50, 50, 16, 16))
        background = pygame.Surface(region.get_size())
        background.fill((240, 240, 240))
        self.assertEqual(pygame.image.tostring(region, 'RGB'),
                         pygame.image.tostring(background, 'RGB'))

    def test_resize_and_mouse_release_do_not_create_a_second_cursor(self):
        resize = pygame.event.Event(pygame.VIDEORESIZE, size=(360, 260))
        release = pygame.event.Event(pygame.MOUSEBUTTONUP,
                                     button=1, pos=(50, 50))
        game, set_cursor, load = self.draw_frame((resize, release))
        self.assertEqual(game.screen.get_size(), (360, 260))
        game.currentTool.handleEvents.assert_any_call(release)
        self.assertTrue(pygame.mouse.get_visible())
        set_cursor.assert_not_called()
        load.assert_not_called()


if __name__ == '__main__':
    unittest.main()
