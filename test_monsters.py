import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pygame

import combat
import dungeon_map
from monsters import Goblin, Orc, SkeletonMage


class MonsterTests(unittest.TestCase):
    def test_goblin_is_fast_and_fragile(self):
        goblin = Goblin(pygame.Rect(10, 10, 40, 40))
        orc = Orc(pygame.Rect(60, 10, 40, 40))
        self.assertLess(goblin.max_hp, orc.max_hp)
        self.assertGreater(goblin.speed, orc.speed)

    def test_orc_contact_takes_two_hearts(self):
        system = combat.CombatSystem()
        player = pygame.Rect(100, 100, 26, 26)
        orc = Orc(player.copy())
        self.assertTrue(system.take_contact_damage(player, [orc]))
        self.assertEqual(system.hp, combat.MAX_HP - 2)

    def test_mage_has_delayed_wide_area_attack(self):
        mage = SkeletonMage(pygame.Rect(10, 10, 40, 40))
        player = pygame.Rect(300, 300, 26, 26)
        bounds = pygame.Rect(0, 0, 800, 600)
        self.assertFalse(mage.update(3.5, player, [], bounds))
        self.assertTrue(mage.telegraphing)
        self.assertFalse(mage.update(0.5, player, [], bounds))
        self.assertTrue(mage.update(0.5, player, [], bounds))

    def test_all_stages_have_their_configured_monsters(self):
        floor = pygame.Rect(0, 0, 728, 446)
        spawns = [dungeon_map.get_monster_spawns(floor, i)
                  for i in range(dungeon_map.get_stage_count())]
        self.assertTrue(any(kind == "goblin" for kind, _ in spawns[0]))
        self.assertTrue(any(kind == "orc" for kind, _ in spawns[1]))
        self.assertTrue(any(kind == "skeleton_mage" for kind, _ in spawns[2]))


if __name__ == "__main__":
    unittest.main()
