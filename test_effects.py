import unittest
from engine.game import Game
from engine.models import ImmuneCard, PathogenCard, Board, Player

class TestCardEffects(unittest.TestCase):
    def setUp(self):
        # Initialize a game with dummy paths (we will manually create cards)
        self.game = Game("dummy_immune.csv", "dummy_pathogen.csv")
        # Reset board state for clean testing
        self.game.board = Board()
        self.game.player = Player("Test Player")
        self.game.player.actions_remaining = 3

    def test_elite_neutrophil(self):
        print("\nTesting Elite Neutrophil...")
        card = ImmuneCard("Elite Neutrophil", "Immune", "Effect Text", 1, 2, 1)
        
        # Test Deployment Effect: Remove 2 infection
        self.game.board.infection_tokens = 5
        card.resolve(self.game, context="deployment")
        self.assertEqual(self.game.board.infection_tokens, 3, "Elite Neutrophil should remove 2 tokens on deployment")
        
        # Test Activation Effect: Prevent Spread
        card.resolve(self.game, context="activation")
        self.assertTrue(self.game.board.flags.get("Prevent_Spread"), "Elite Neutrophil should set Prevent_Spread flag on activation")

    def test_chemokine_signaling(self):
        print("\nTesting Chemokine Signaling...")
        card = ImmuneCard("Chemokine Signaling", "Immune", "Effect Text", 1, 0, 1)
        
        # Test Deployment: Refund Action
        initial_actions = self.game.player.actions_remaining
        card.resolve(self.game, context="deployment")
        self.assertEqual(self.game.player.actions_remaining, initial_actions + 1, "Chemokine Signaling should refund 1 action")

    def test_natural_killer_cell(self):
        print("\nTesting Natural Killer Cell...")
        card = ImmuneCard("Natural Killer Cell", "Immune", "Effect Text", 1, 3, 1)
        
        # Test Activation: Remove 3 tokens + Gain 1 Cytokine
        self.game.board.infection_tokens = 5
        self.game.player.cytokines = 0
        card.resolve(self.game, context="activation")
        
        self.assertEqual(self.game.board.infection_tokens, 2, "NK Cell should remove 3 tokens (2 base + bonus logic in effect?)") 
        # Note: effect_natural_killer in effects.py says remove 3.
        self.assertEqual(self.game.player.cytokines, 1, "NK Cell should gain 1 cytokine")

    def test_cytokine_il12(self):
        print("\nTesting IL-12...")
        card = ImmuneCard("IL-12", "Cytokine", "Effect Text", 0, 0, 1)
        
        # Test Draw: Gain 1 Cytokine (No bonus)
        self.game.player.cytokines = 0
        card.resolve(self.game, context="draw")
        self.assertEqual(self.game.player.cytokines, 1, "IL-12 should give 1 cytokine base")
        
        # Test Bonus: With Dendritic Cell
        dc = ImmuneCard("Dendritic Cell", "Immune", "Effect", 1, 1, 1, sub_type="Dendritic")
        self.game.player.deployed_cards.append(dc)
        card.resolve(self.game, context="draw")
        self.assertEqual(self.game.player.cytokines, 3, "IL-12 should give 1+1 (total 2) with DC. Total now 3.")

    def test_pathogen_acute_inflammation(self):
        print("\nTesting Acute Inflammation...")
        card = PathogenCard("Acute Inflammation", "Pathogen", "Effect", 0, 0, "", "Virus")
        
        # Test Resolution: Add tokens = Infectivity, Deal Damage
        self.game.board.infectivity = 3
        self.game.board.gravity = 2
        self.game.board.damage = 0
        self.game.board.infection_tokens = 0
        
        card.resolve(self.game, context="resolution")
        
        self.assertEqual(self.game.board.infection_tokens, 3, "Should add tokens equal to infectivity (3)")
        # Damage logic in effect: game.board.take_damage(1, damage) -> 1 * gravity(2) = 2 damage?
        # effect_pathogen_acute_inflammation: game.board.take_damage(1, damage)
        self.assertEqual(self.game.board.damage, 2, "Should deal immediate damage (1 * Gravity)")

    def test_dsl_scripts(self):
        print("\nTesting DSL Scripts...")
        
        # Test REMOVE_INFECTION
        card = ImmuneCard("DSL Test 1", "Immune", "", 1, 1, 1, script="REMOVE_INFECTION:5")
        self.game.board.infection_tokens = 10
        card.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.infection_tokens, 5, "DSL REMOVE_INFECTION:5 failed")
        
        # Test GAIN_CYTOKINE
        card = ImmuneCard("DSL Test 2", "Immune", "", 1, 1, 1, script="GAIN_CYTOKINE:3")
        self.game.player.cytokines = 0
        card.resolve(self.game, context="activation")
        self.assertEqual(self.game.player.cytokines, 3, "DSL GAIN_CYTOKINE:3 failed")
        
        # Test BUFF_ATTACK
        card = ImmuneCard("DSL Test 3", "Immune", "", 1, 1, 1, script="BUFF_ATTACK:2")
        card.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.active_buffs.get("Global_Attack_Boost"), 2, "DSL BUFF_ATTACK:2 failed")
        
        # Test HEAL
        card = ImmuneCard("DSL Test 4", "Immune", "", 1, 1, 1, script="HEAL:5")
        self.game.board.damage = 10
        card.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.damage, 5, "DSL HEAL:5 failed")

if __name__ == '__main__':
    unittest.main()
