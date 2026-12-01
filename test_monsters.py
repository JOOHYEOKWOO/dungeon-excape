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

    def test_orc_contact_takes_two_hearts_and_same_orc_waits_one_second(self):
        system = combat.CombatSystem()
        player = pygame.Rect(100, 100, 26, 26)
        orc = Orc(player.copy())
        self.assertTrue(system.take_contact_damage(player, [orc]))
        self.assertEqual(system.hp, combat.MAX_HP - 2)
        self.assertFalse(system.take_contact_damage(player, [orc]))
        system.update(0.99)
        self.assertFalse(system.take_contact_damage(player, [orc]))
        system.update(0.01)
        self.assertTrue(system.take_contact_damage(player, [orc]))
        self.assertEqual(system.hp, combat.MAX_HP - 3)

    def test_a_second_monster_has_its_own_contact_cooldown(self):
        system = combat.CombatSystem()
        player = pygame.Rect(100, 100, 26, 26)
        first = Goblin(player.copy())
        second = Orc(player.copy())
        self.assertTrue(system.take_contact_damage(player, [first]))
        self.assertTrue(system.take_contact_damage(player, [first, second]))
        self.assertEqual(system.hp, combat.MAX_HP - 3)

    def test_monster_follows_path_around_a_wall(self):
        bounds = pygame.Rect(0, 0, 160, 120)
        walls = [
            pygame.Rect(x, y, 40, 40)
            for y in (0, 40, 80)
            for x in (0, 40, 80, 120)
            if (x, y) in {(0, 0), (40, 0), (80, 0), (120, 0),
                          (0, 40), (40, 40), (80, 40), (120, 40),
                          (0, 80), (40, 80), (80, 80), (120, 80)}
        ]
        # Carve a walkable corridor around an interior obstacle.
        walls.remove(pygame.Rect(0, 40, 40, 40))
        walls.remove(pygame.Rect(120, 40, 40, 40))
        monster = Goblin(pygame.Rect(10, 45, 20, 20))
        target = pygame.Rect(130, 45, 20, 20)
        # Direct route is blocked; pathing should still make progress around the wall.
        for _ in range(120):
            monster.update(0.05, target, walls, bounds)
        self.assertNotEqual(monster.rect.center, (20, 55))
        self.assertFalse(any(monster.rect.colliderect(wall) for wall in walls))

    def test_mage_has_three_delayed_attack_zones_and_cooldown(self):
        mage = SkeletonMage(pygame.Rect(10, 10, 40, 40))
        player = pygame.Rect(300, 300, 26, 26)
        bounds = pygame.Rect(0, 0, 800, 600)
        self.assertFalse(mage.update(2.0, player, [], bounds))
        self.assertEqual(len(mage.attack_zones), 3)
        self.assertFalse(mage.update(0.5, player, [], bounds))
        self.assertFalse(mage.update(0.5, player, [], bounds))
        self.assertFalse(mage.attack_zones)
        self.assertFalse(mage.update(1.99, player, [], bounds))
        self.assertEqual(len(mage.attack_zones), 0)
        self.assertFalse(mage.update(0.01, player, [], bounds))
        self.assertEqual(len(mage.attack_zones), 3)

    def test_all_stages_have_their_configured_monsters_and_separate_boss_stage(self):
        floor = pygame.Rect(0, 0, 728, 446)
        spawns = [dungeon_map.get_monster_spawns(floor, i)
                  for i in range(dungeon_map.get_stage_count())]
        self.assertTrue(any(kind == "goblin" for kind, _ in spawns[0]))
        self.assertTrue(any(kind == "orc" for kind, _ in spawns[1]))
        self.assertFalse(any(kind == "skeleton_mage" for stage in spawns[:-1] for kind, _ in stage))
        self.assertEqual([kind for kind, _ in spawns[-1]], ["skeleton_mage"])


if __name__ == "__main__":
    unittest.main()
