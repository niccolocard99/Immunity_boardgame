import os
import sys

# Add the current directory to path so we can import engine
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from engine_v2.game import Game

def print_state(game: Game):
    print(f"\n--- TURN {game.board.turn} ---")
    print(f"Infection Tokens: {game.board.infection_tokens}")
    print(f"Damage: {game.board.damage}/{game.board.max_damage}")
    print(f"Infectivity: {game.board.infectivity} | Gravity: {game.board.gravity}")
    print("-" * 30)
    print(f"Player: {game.player.name} | Cytokines: {game.player.cytokines}")
    
    print("\nSHOP:")
    for i, card in enumerate(game.shop):
        print(f"  [{i}] {card.name} (Cost: {card.cost}, Atk: {card.attack})")
        
    print("\nHAND:")
    if not game.player.hand:
        print("  (Empty)")
    for i, card in enumerate(game.player.hand):
        print(f"  [{i}] {card.name} (Atk: {card.attack})")
        
    print("\nDEPLOYED:")
    if not game.player.deployed_cards:
        print("  (None)")
    else:
        for i, card in enumerate(game.player.deployed_cards):
            status = "(Exhausted)" if card.is_tapped else "(Ready)"
            print(f"  [{i}] {card.name} (Atk: {card.attack}) {status}")

def main():
    base_path = "/Users/niccoloc/Desktop/Immunity_boadgame"
    immune_csv = os.path.join(base_path, "Immunity_immune_cards_V2.csv")
    pathogen_csv = os.path.join(base_path, "Immunity_pathogen_cards_V2.csv")
    
    game = Game(immune_csv, pathogen_csv)
    game.start_game(initial_infectivity=2, initial_gravity=1)
    
    while not game.game_over:
        # Immune Phase
        game.immune_phase_start()
        
        while True:
            print_state(game)
            print(f"Actions Remaining: {game.player.actions_remaining}")
            print("\nActions:")
            print("  b [index] - Buy card from Shop")
            print("  d [index] - Deploy card from Hand")
            print("  a [index] - Activate deployed card")
            print("  k [index] - Attack with deployed card")
            print("  p         - Pass turn (End Immune Phase)")
            print("  q         - Quit game")
            
            cmd = input("\n> ").strip().lower()
            
            if cmd == 'q':
                print("Quitting...")
                return
            elif cmd == 'p':
                break
            elif cmd.startswith('b '):
                try:
                    idx = int(cmd.split()[1])
                    game.buy_card_action(idx)
                except (ValueError, IndexError):
                    print("Invalid index.")
            elif cmd.startswith('d '):
                try:
                    idx = int(cmd.split()[1])
                    game.deploy_card_action(idx)
                except (ValueError, IndexError):
                    print("Invalid index.")
            elif cmd.startswith('a '):
                try:
                    parts = cmd.split()
                    idx = int(parts[1])
                    target_idx = None
                    antigen = None
                    
                    if len(parts) > 2:
                        try:
                            target_idx = int(parts[2])
                        except ValueError:
                            print("Invalid target index.")
                            continue
                            
                    if len(parts) > 3:
                        antigen = parts[3]
                        
                    game.activate_card_action(idx, target_index=target_idx, antigen=antigen)
                except (ValueError, IndexError):
                    print("Invalid index.")
            elif cmd.startswith('k '):
                try:
                    idx = int(cmd.split()[1])
                    game.attack_card_action(idx)
                except (ValueError, IndexError):
                    print("Invalid index.")
            else:
                print("Unknown command.")

        if game.game_over:
            break
            
        # Pathogen Phase
        input("\nPress Enter to start Pathogen Phase...")
        game.pathogen_phase()
        
        if game.game_over:
            break
            
        game.board.turn += 1

    print("\n" + "="*60)
    if game.win:
        print("CONGRATULATIONS! YOU WON!")
    else:
        print("GAME OVER. YOU LOST.")
    print("="*60)

if __name__ == "__main__":
    main()
