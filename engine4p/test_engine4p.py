"""
Tests for the 4-Player Cooperative Game Engine.
Uses unittest instead of pytest for compatibility.
"""
import unittest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine4p.game import Game
from engine4p.models import Player, APC, TCell, BCell

# Paths to card data
IMMUNE_CARDS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Immunity_immune_cards_V2.csv")
PATHOGEN_CARDS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Immunity_pathogen_cards_V2.csv")


class TestGameInitialization(unittest.TestCase):
    """Tests for game initialization with 4 players."""

    def test_game_creates_four_players(self):
        """Game should initialize with 4 players by default."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        self.assertEqual(len(game.players), 4)
        self.assertEqual(game.players[0].name, "Player 1")
        self.assertEqual(game.players[1].name, "Player 2")
        self.assertEqual(game.players[2].name, "Player 3")
        self.assertEqual(game.players[3].name, "Player 4")

    def test_current_player_starts_at_zero(self):
        """Current player index should start at 0."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        self.assertEqual(game.current_player_index, 0)
        self.assertEqual(game.current_player, game.players[0])

    def test_player_property_returns_current_player(self):
        """The player property (for backwards compatibility) should return current_player."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        self.assertEqual(game.player, game.current_player)


class TestTurnRotation(unittest.TestCase):
    """Tests for turn rotation between players."""

    def test_next_turn_advances_player(self):
        """next_turn should advance current_player_index."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        self.assertEqual(game.current_player_index, 0)
        
        game.next_turn()
        self.assertEqual(game.current_player_index, 1)
        self.assertEqual(game.current_player.name, "Player 2")
        
        game.next_turn()
        self.assertEqual(game.current_player_index, 2)
        self.assertEqual(game.current_player.name, "Player 3")
        
        game.next_turn()
        self.assertEqual(game.current_player_index, 3)
        self.assertEqual(game.current_player.name, "Player 4")

    def test_next_turn_wraps_around(self):
        """next_turn should wrap from Player 4 back to Player 1."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        # Go through all 4 players
        for _ in range(4):
            game.next_turn()
        
        self.assertEqual(game.current_player_index, 0)
        self.assertEqual(game.current_player.name, "Player 1")

    def test_turn_counter_increments(self):
        """Board turn counter should increment with next_turn."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        initial_turn = game.board.turn
        game.next_turn()
        self.assertEqual(game.board.turn, initial_turn + 1)


class TestStartGame(unittest.TestCase):
    """Tests for the start_game method with multiple players."""

    def test_all_players_get_initial_cards(self):
        """All 4 players should draw 3 cards at game start."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        for player in game.players:
            self.assertEqual(len(player.hand), 3, f"{player.name} should have 3 cards")


class TestCrossPlayerInteraction(unittest.TestCase):
    """Tests for interactions between different players' cards."""

    def test_find_card_owner(self):
        """find_card_owner should correctly identify which player owns a card."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        # Get a card from player 1's hand
        if game.players[0].hand:
            card = game.players[0].hand[0]
            owner = game.find_card_owner(card)
            self.assertEqual(owner, game.players[0])

    def test_get_all_deployed_cards_empty_at_start(self):
        """get_all_deployed_cards should return empty list at game start."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        all_deployed = game.get_all_deployed_cards()
        self.assertEqual(len(all_deployed), 0)

    def test_cross_player_training(self):
        """Player 1's APC should be able to train Player 2's T Cell."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        # Create mock cards for testing
        apc = APC("Test Dendritic Cell", "Innate", "Test", cost=2, attack=1, copies=1)
        apc.collected_antigens = ["Red"]
        
        t_cell = TCell("Test Cytotoxic T Cell", "Adaptive", "Test", cost=3, attack=2, copies=1)
        
        # Deploy to different players
        game.players[0].deployed_cards.append(apc)
        game.players[1].deployed_cards.append(t_cell)
        
        # Train P2's T Cell with P1's APC
        result = game.train_card(apc, t_cell)
        
        self.assertTrue(result)
        self.assertEqual(t_cell.antigen_profile, "Red")

    def test_cross_player_training_logged(self):
        """Cross-player training should log both player names."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        game.logs.clear()  # Clear startup logs
        
        # Create mock cards
        apc = APC("Test Dendritic Cell", "Innate", "Test", cost=2, attack=1, copies=1)
        apc.collected_antigens = ["Blue"]
        
        t_cell = TCell("Test Cytotoxic T Cell", "Adaptive", "Test", cost=3, attack=2, copies=1)
        
        # Deploy to different players
        game.players[0].deployed_cards.append(apc)
        game.players[2].deployed_cards.append(t_cell)  # Player 3
        
        # Train
        game.train_card(apc, t_cell)
        
        # Check log contains cross-player info
        log_text = " ".join(game.logs)
        self.assertIn("Player 1", log_text)
        self.assertIn("Player 3", log_text)


class TestPlayerActions(unittest.TestCase):
    """Tests for player-specific actions."""

    def test_deploy_adds_to_current_player(self):
        """deploy_card_action should deploy to current player's board."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        game.immune_phase_start()  # Give actions
        
        initial_hand_size = len(game.current_player.hand)
        initial_deployed_size = len(game.current_player.deployed_cards)
        
        if initial_hand_size > 0:
            game.deploy_card_action(0)
            
            self.assertEqual(len(game.current_player.hand), initial_hand_size - 1)
            self.assertEqual(len(game.current_player.deployed_cards), initial_deployed_size + 1)

    def test_different_player_buys_different_cards(self):
        """Each player should be able to buy cards independently."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        # Setup Player 1 for buying
        game.immune_phase_start()
        game.current_player.cytokines = 10
        game.current_player.actions_remaining = 3
        
        p1_hand_before = len(game.players[0].hand)
        game.buy_card_action(0)  # Player 1 buys
        p1_hand_after = len(game.players[0].hand)
        
        # Switch to Player 2
        game.next_turn()
        game.immune_phase_start()
        game.current_player.cytokines = 10
        game.current_player.actions_remaining = 3
        
        # Measure AFTER immune_phase_start since it may draw cytokine cards
        p2_hand_before = len(game.players[1].hand)
        game.buy_card_action(0)  # Player 2 buys
        p2_hand_after = len(game.players[1].hand)
        
        # Both players should have gained 1 card from buying
        self.assertEqual(p1_hand_after, p1_hand_before + 1)
        self.assertEqual(p2_hand_after, p2_hand_before + 1)


class TestDebugMode(unittest.TestCase):
    """Tests for debug mode functionality."""

    def test_debug_no_game_over_flag(self):
        """Debug mode should prevent game over even at max damage."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.debug_no_game_over = True
        game.start_game()
        
        # Set damage way over max
        game.board.damage = 1000
        game.check_game_over()
        
        self.assertFalse(game.game_over)  # Should NOT be game over due to debug flag


class TestGetState(unittest.TestCase):
    """Tests for game state serialization."""

    def test_get_state_returns_all_players(self):
        """get_state should return data for all 4 players."""
        game = Game(IMMUNE_CARDS_PATH, PATHOGEN_CARDS_PATH)
        game.start_game()
        
        state = game.get_state()
        
        self.assertIn("players", state)
        self.assertEqual(len(state["players"]), 4)
        self.assertEqual(state["current_player_index"], 0)
        self.assertEqual(state["current_player_name"], "Player 1")


if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
