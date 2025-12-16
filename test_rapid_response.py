from engine_v2.game import Game
from engine_v2.models import Neutrophil

def test_rapid_response():
    print("Initializing Game...")
    game = Game("Immunity_immune_cards_V2.csv", "Immunity_pathogen_cards_V2.csv")
    
    # Setup
    game.player.cytokines = 5
    game.player.actions_remaining = 10
    
    # Create a Rapid Response Neutrophil and add to shop
    rrn = Neutrophil("Rapid Response Neutrophil", "Immune", "Can be bought and played directly for free", 
                     cost=1, attack=2, copies=1, sub_type="Neutrophil")
    
    game.shop = [rrn]
    
    print(f"\nInitial State:")
    print(f"  Cytokines: {game.player.cytokines}")
    print(f"  Hand: {len(game.player.hand)} cards")
    print(f"  Deployed: {len(game.player.deployed_cards)} cards")
    print(f"  Shop: {[c.name for c in game.shop]}")
    
    print("\n--- Test: Buy Rapid Response Neutrophil ---")
    game.buy_card_action(0)
    
    print(f"\nFinal State:")
    print(f"  Cytokines: {game.player.cytokines} (should still be 5)")
    print(f"  Hand: {len(game.player.hand)} cards (should be 0)")
    print(f"  Deployed: {len(game.player.deployed_cards)} cards (should be 1)")
    print(f"  Shop: {[c.name for c in game.shop]} (should be empty)")
    
    # Verify
    if (game.player.cytokines == 5 and 
        len(game.player.hand) == 0 and 
        len(game.player.deployed_cards) == 1 and
        len(game.shop) == 0):
        print("\n✅ SUCCESS: Rapid Response Neutrophil bought for free and deployed!")
    else:
        print("\n❌ FAILURE: Something went wrong")
        
    print(f"\nLogs:")
    for log in game.logs[-3:]:
        print(f"  - {log}")

if __name__ == "__main__":
    test_rapid_response()
