import sys
import os

# Add the current directory to sys.path so we can import engine_v2
sys.path.append(os.getcwd())

from engine_v2.data_loader import load_immune_cards
from engine_v2.models import BCell, TCell, APC, Cytokine, Neutrophil, ILC, Terrain, SpecialCard, SupportCard, ImmuneCard
from engine_v2.game import Game

def test_card_loading():
    print("Testing Card Loading...")
    immune_cards, cytokine_cards = load_immune_cards("Immunity_immune_cards_V2.csv")
    
    # Check counts
    print(f"Loaded {len(immune_cards)} immune cards and {len(cytokine_cards)} cytokine cards.")
    
    # Verify types
    b_cells = [c for c in immune_cards if isinstance(c, BCell)]
    t_cells = [c for c in immune_cards if isinstance(c, TCell)]
    apcs = [c for c in immune_cards if isinstance(c, APC)]
    neutrophils = [c for c in immune_cards if isinstance(c, Neutrophil)]
    
    print(f"Found {len(b_cells)} B Cells")
    print(f"Found {len(t_cells)} T Cells")
    print(f"Found {len(apcs)} APCs")
    print(f"Found {len(neutrophils)} Neutrophils")
    
    assert len(b_cells) > 0, "No B Cells loaded!"
    assert len(t_cells) > 0, "No T Cells loaded!"
    assert len(apcs) > 0, "No APCs loaded!"
    
    # Verify specific card
    dendritic = next((c for c in apcs if "Dendritic" in c.name), None)
    assert dendritic is not None, "Dendritic Cell not found or not classified as APC"
    assert isinstance(dendritic, APC), "Dendritic Cell is not an APC"
    
    print("Card Loading Tests Passed!")

def test_training_mechanic():
    print("\nTesting Training Mechanic...")
    game = Game("Immunity_immune_cards_V2.csv", "Immunity_pathogen_cards_V2.csv")
    
    # Manually create cards for testing
    dendritic = APC("Dendritic Cell", "Special", "Effect", 1, 1, 1, "Special")
    naive_t = TCell("Naive T Cell", "T Cell", "Effect", 1, 1, 1, "T Cell")
    
    # Setup
    game.player.deployed_cards.append(dendritic)
    game.player.deployed_cards.append(naive_t)
    
    # Give antigen to Dendritic Cell
    dendritic.collected_antigens.append("Red")
    
    # Train
    success = game.train_card(dendritic, naive_t, "Red")
    
    assert success, "Training failed"
    assert naive_t.antigen_profile == "Red", f"T Cell did not receive antigen! Got {naive_t.antigen_profile}"
    
    print("Training Mechanic Test Passed!")

def test_game_loop_integration():
    print("\nTesting Game Loop Integration...")
    game = Game("Immunity_immune_cards_V2.csv", "Immunity_pathogen_cards_V2.csv")
    game.start_game()
    game.immune_phase_start() # Initialize actions
    
    # Check if we can deploy a card
    if game.player.hand:
        card = game.player.hand[0]
        print(f"Attempting to deploy {card}")
        game.deploy_card_action(0)
        assert len(game.player.deployed_cards) > 0, "Deployment failed"
        print("Deployment successful")
        
    print("Game Loop Integration Test Passed!")

if __name__ == "__main__":
    test_card_loading()
    test_training_mechanic()
    test_game_loop_integration()
