"""Clear Trace Marks clears recorded points, not pen identities."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from activity import Gtk, PhysicsActivity
from myelements import Elements
from physics import PhysicsGame


class ClearTraceTest(unittest.TestCase):

    def setUp(self):
        self.activity = SimpleNamespace(remove_alert=Mock())
        self.game = PhysicsGame(self.activity)
        self.activity.game = self.game
        self.game.world = Elements((320, 240))
        self.game.world.add.ground()
        self.track = self.game.toolList['Track']
        self.alert = object()

    def attach_pen(self, point, color):
        body = self.game.world.add.ball(point, 15)
        self.track.constructor(point, color, share=False)
        return body

    def clear(self, response):
        PhysicsActivity.clear_trace_alert_cb(self.activity, self.alert,
                                            response)

    def test_new_pen_does_not_replace_a_pen_after_clearing_twice(self):
        first = self.attach_pen((60, 80), (40, 120, 220))
        second = self.attach_pen((150, 80), (220, 90, 60))
        initial_keys = set(self.game.trackinfo)
        self.game.full_pos_list = [[60, 80], [150, 80]]
        for _ in range(2):
            self.clear(Gtk.ResponseType.OK)
            self.assertEqual(self.game.full_pos_list, [[], []])
        third = self.attach_pen((240, 80), (60, 150, 90))

        self.assertEqual(len(self.game.trackinfo), 3)
        self.assertTrue(initial_keys.issubset(self.game.trackinfo))
        self.assertEqual(
            [body.userData['track_indices'] for body in (first, second, third)],
            [[0], [1], [2]]
        )
        self.assertEqual(len(self.game.world.world.joints), 3)
        self.activity.remove_alert.assert_called_with(self.alert)

    def test_cancelling_leaves_points_and_pen_ids_unchanged(self):
        self.attach_pen((60, 80), (40, 120, 220))
        self.game.full_pos_list = [[60, 80]]
        self.clear(Gtk.ResponseType.CANCEL)
        self.assertEqual(self.game.full_pos_list, [[60, 80]])
        self.assertEqual(self.game.tracked_bodies, 1)
        self.assertEqual(len(self.game.trackinfo), 1)


if __name__ == '__main__':
    unittest.main()
