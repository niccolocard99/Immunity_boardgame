import unittest
from engine.game import Game
from engine.models import ImmuneCard, Board, Player

class TestComplexEffects(unittest.TestCase):
    def setUp(self):
        self.game = Game("dummy.csv", "dummy.csv")
        self.game.board = Board()
        self.game.player = Player("Test Player")
        self.game.player.actions_remaining = 3
        self.game.player.cytokines = 10 # Infinite resources for testing mechanics

    def test_novice_b_cell_activation(self):
        print("\nTesting Novice B Cell Logic...")
        # Setup: Red Infection
        self.game.board.infection_tokens = {"Red": 10, "Blue": 0, "Green": 0, "Yellow": 0}
        
        # Card: Novice B Cell (Specific to Red)
        b_cell = ImmuneCard("Novice B Cell", "Immune", "Effect", 1, 0, 1, sub_type="B Cell")
        b_cell.antigen_profile = "Red"
        self.game.player.deployed_cards.append(b_cell)
        
        # Case 1: Fail (No Helper T)
        print("  Case 1: No Helper T -> Should fail/weak attack")
        b_cell.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.infection_tokens["Red"], 10, "Should not remove tokens without Helper T")
        
        # Case 2: Helper T present but NO Antigen
        print("  Case 2: Helper T present (No Antigen) -> Should fail")
        th_cell = ImmuneCard("Helper T Cell", "Immune", "Effect", 1, 0, 1, sub_type="Helper T Cell")
        self.game.player.deployed_cards.append(th_cell)
        b_cell.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.infection_tokens["Red"], 10, "Should not remove tokens if Th doesn't have antigen")
        
        # Case 3: Helper T HAS Red Antigen -> Success
        print("  Case 3: Helper T has Red Antigen -> Success")
        th_cell.collected_antigens.append("Red")
        b_cell.resolve(self.game, context="activation")
        self.assertEqual(self.game.board.infection_tokens["Red"], 5, "Should remove 5 tokens (Attack 5)")

    def test_spawning_neutrophil(self):
        print("\nTesting Spawning (IL-1b)...")
        # Setup: Neutrophil present to trigger bonus
        neutrophil = ImmuneCard("Rapid Response Neutrophil", "Immune", "", 1, 2, 1, sub_type="Neutrophil")
        self.game.player.deployed_cards.append(neutrophil)
        
        # Play IL-1b
        il1b = ImmuneCard("IL-1β", "Cytokine", "Effect", 0, 0, 1)
        initial_count = len(self.game.player.deployed_cards)
        
        il1b.resolve(self.game, context="draw") # Cytokines trigger on 'draw' usually, or manual resolve
        # Note: In game.py, cytokines resolve on draw.
        
        # Check if new card added
        new_count = len(self.game.player.deployed_cards)
        self.assertEqual(new_count, initial_count + 1, "Should spawn 1 new unit")
        spawned = self.game.player.deployed_cards[-1]
        self.assertEqual(spawned.name, "Summoned Neutrophil", "Spawned unit should be Neutrophil")

    def test_conditional_cytokine_il12(self):
        print("\nTesting IL-12 Bonus...")
        il12 = ImmuneCard("IL-12", "Cytokine", "Effect", 0, 0, 1)
        
        # Case 1: Base (1 Cytokine)
        self.game.player.cytokines = 0
        il12.resolve(self.game, context="draw")
        self.assertEqual(self.game.player.cytokines, 1, "Base IL-12 gives 1")
        
        # Case 2: With Dendritic Cell (+1 Bonus)
        dc = ImmuneCard("Dendritic Cell", "Immune", "", 1, 0, 1, sub_type="Dendritic")
        self.game.player.deployed_cards.append(dc)
        
        self.game.player.cytokines = 0
        il12.resolve(self.game, context="draw")
        self.assertEqual(self.game.player.cytokines, 2, "With DC, IL-12 gives 2")

    def test_mode_switching_ifn_gamma(self):
        print("\nTesting Mode Switching (IFN-gamma)...")
        ifn = ImmuneCard("IFN-γ", "Cytokine", "Effect", 0, 0, 1)
        
        # Setup: NK Cell present
        nk = ImmuneCard("Natural Killer Cell", "Immune", "", 1, 0, 1, sub_type="Natural Killer")
        self.game.player.deployed_cards.append(nk)
        
        # Trigger
        ifn.resolve(self.game, context="draw")
        
        # Check Flag
        self.assertTrue(self.game.board.active_buffs.get("M1_Mode"), "Should activate M1 Mode")

if __name__ == '__main__':
    unittest.main()
