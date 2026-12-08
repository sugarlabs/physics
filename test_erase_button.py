"""Erase All stays in sync with the canvas even when Physics is paused."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')

import pygame

from physics import PhysicsGame
from tools import Tool


class EraseButtonTest(unittest.TestCase):

    def setUp(self):
        driver = patch.dict('os.environ', {'SDL_VIDEODRIVER': 'dummy'})
        driver.start()
        self.addCleanup(driver.stop)
        pygame.display.init()
        self.addCleanup(pygame.display.quit)
        pygame.display.set_mode((320, 240), pygame.RESIZABLE)
        pygame.event.clear()

    def run_frames(self, paused, capture=None):
        state = False

        def set_sensitive(value):
            nonlocal state
            state = value

        button = SimpleNamespace(get_sensitive=lambda: state,
                                 set_sensitive=Mock(side_effect=set_sensitive))
        game = PhysicsGame(SimpleNamespace(clear_all=button,
                                           clear_trace=Mock()))
        game.canvas = Mock()
        sizes = []
        observed = []

        class TestTool(Tool):
            def handleEvents(self, event):
                if event.type != pygame.USEREVENT:
                    return super().handleEvents(event)
                if event.action == 'draw_fixture':
                    game.world.add.set_color((60, 135, 220))
                    self.fixture = game.world.add.ball((160, 105), 29)
                elif event.action == 'erase_fixture':
                    game.world.world.DestroyBody(self.fixture)
                else:
                    return super().handleEvents(event)

        game.currentTool = TestTool(game)
        if paused:
            pygame.event.post(pygame.event.Event(pygame.USEREVENT,
                                                 action='stop_start_toggle'))
        pygame.event.post(pygame.event.Event(pygame.USEREVENT,
                                             action='draw_fixture'))

        def capture_frame():
            observed.append(state)
            sizes.append(len(game.world.world.bodies))
            if capture:
                capture(game.screen, state, game.world.run_physics)
            if len(observed) == 2:
                pygame.event.post(
                    pygame.event.Event(pygame.USEREVENT,
                                       action='erase_fixture'))
            elif len(observed) == 3:
                game.running = False

        with patch('physics.Gtk.events_pending', return_value=False), \
                patch('pygame.mouse.set_cursor'), \
                patch('pygame.display.flip', side_effect=capture_frame):
            game.run()

        self.assertEqual(game.world.run_physics, not paused)
        self.assertEqual(sizes, [3, 3, 2])
        return observed, button.set_sensitive

    def test_erase_all_enables_and_disables_while_paused(self):
        observed, set_sensitive = self.run_frames(paused=True)
        self.assertEqual(observed, [True, True, False])
        self.assertEqual(set_sensitive.call_count, 2)

    def test_erase_all_still_tracks_the_canvas_when_running(self):
        observed, set_sensitive = self.run_frames(paused=False)
        self.assertEqual(observed, [True, True, False])
        self.assertEqual(set_sensitive.call_count, 2)


if __name__ == '__main__':
    unittest.main()
