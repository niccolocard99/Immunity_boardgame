import unittest
import os
from engine.game import Game
from engine.models import ImmuneCard

class TestImmunityEngine(unittest.TestCase):
    def setUp(self):
        base_path = "/Users/niccoloc/Desktop/Immunity_boadgame"
        self.immune_csv = os.path.join(base_path, "Immunity_immune_cards_V2.csv")
        self.pathogen_csv = os.path.join(base_path, "Immunity_pathogen_cards_V2.csv")
        self.game = Game(self.immune_csv, self.pathogen_csv)

    def test_initial_state(self):
        self.game.start_game()
        self.assertEqual(len(self.game.player.hand), 5)
        self.assertEqual(self.game.player.cytokines, 0)
        self.assertEqual(self.game.board.damage, 0)

    def test_pathogen_phase(self):
        self.game.start_game()
        # Mock drawing a specific card if possible, or just run phase
        initial_infectivity = self.game.board.infectivity
        self.game.pathogen_phase()
        # Check if logs exist
        self.assertTrue(len(self.game.logs) > 0)
        # Check if board state changed (infectivity or tokens)
        # Note: Random card drawn, so exact state hard to predict without mocking deck.
        # But we can check if deck size decreased.
        # self.assertEqual(len(self.game.pathogen_deck.cards), ... ) # Deck logic reshuffles if empty?

    def test_immune_phase(self):
        self.game.start_game()
        self.game.immune_phase_start()
        self.assertEqual(self.game.player.cytokines, 1)

    def test_deployment(self):
        self.game.start_game()
        self.game.player.gain_cytokine(10) # Give resources
        
        # Find a deployable card
        card_to_deploy = None
        idx = -1
        for i, c in enumerate(self.game.player.hand):
            if c.cost <= self.game.player.cytokines:
                card_to_deploy = c
                idx = i
                break
        
        if card_to_deploy:
            self.game.deploy_card_action(idx)
            self.assertIn(card_to_deploy, self.game.player.deployed_cards)
            self.assertNotIn(card_to_deploy, self.game.player.hand)

if __name__ == '__main__':
    unittest.main()
