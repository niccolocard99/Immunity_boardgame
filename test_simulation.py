import os
import sys
import random

import argparse

# Add the current directory to path so we can import engine
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from engine.game import Game
from engine.models import ImmuneCard

def run_simulation(turns=3):
    print(f"\nRunning {turns}-turn simulation...")
    base_path = "/Users/niccoloc/Desktop/Immunity_boadgame"
    immune_csv = os.path.join(base_path, "Immunity_immune_cards_V2.csv")
    pathogen_csv = os.path.join(base_path, "Immunity_pathogen_cards_V2.csv")
    
    game = Game(immune_csv, pathogen_csv)
    game.start_game()
    
    for turn in range(turns):
        if game.game_over:
            break
            
        print(f"\n--- SIMULATION TURN {turn+1} ---")
        
        # Immune Phase
        game.immune_phase_start()
        
        # AI Logic:
        # 1. Buy affordable cards
        # 2. Deploy everything
        # 3. Activate everything
        
        # Buy
        while game.player.actions_remaining > 0:
            affordable = [i for i, c in enumerate(game.shop) if c.cost <= game.player.cytokines]
            if not affordable:
                break
            # Buy random affordable
            idx = random.choice(affordable)
            print(f"Sim: Buying {game.shop[idx].name}")
            game.buy_card_action(idx)
            
        # Deploy
        while game.player.hand and game.player.actions_remaining > 0:
            # Deploy first card
            print(f"Sim: Deploying {game.player.hand[0].name}")
            game.deploy_card_action(0)
            
        # Activate
        for i, card in enumerate(game.player.deployed_cards):
            if game.player.actions_remaining <= 0:
                break
            if not card.is_tapped:
                print(f"Sim: Activating {card.name}")
                # Try to activate ability
                activated = game.activate_card_action(i)
                if not activated and game.player.actions_remaining > 0:
                    # If no ability (or failed), try to attack
                    print(f"Sim: Attacking with {card.name}")
                    game.attack_card_action(i)
        
        if game.game_over:
            break
            
        # Pathogen Phase
        game.pathogen_phase()
        if game.game_over:
            break
            
        game.board.turn += 1
        
    print("Simulation finished.")
    print(f"Final Damage: {game.board.damage}")
    print(f"Final Infection: {game.board.infection_tokens}")

def run_antigen_test_scenario():
    print("\n=== ANTIGEN TEST SCENARIO ===")
    game = Game("Immunity_immune_cards_V2.csv", "Immunity_pathogen_cards_V2.csv")
    game.start_game(initial_infectivity=0, initial_gravity=0)
    
    # Setup Fixed Board
    game.board.infection_tokens = {"Red": 5, "Blue": 0, "Green": 0, "Yellow": 0}
    print(f"Board Infection: {game.board.infection_tokens}")
    
    # Give Player Cards
    # 1. Dendritic Cell (APC)
    # 2. Naive T Cell (Adaptive)
    dendritic = ImmuneCard("Dendritic Cell", "Immune", "Effect", 1, 2, 1, sub_type="Dendritic Cell")
    naive_t = ImmuneCard("Naive T Cell", "Immune", "Effect", 1, 2, 1, sub_type="T Cell")
    
    game.player.hand = [dendritic, naive_t]
    game.player.cytokines = 10 # Infinite resources
    game.player.actions_remaining = 10
    
    # 1. Deploy Dendritic
    print("Sim: Deploying Dendritic Cell")
    game.deploy_card_action(0)
    
    # 2. Deploy Naive T
    print("Sim: Deploying Naive T Cell")
    game.deploy_card_action(0)
    
    # 3. Activate Dendritic (Attack Red -> Collect Red)
    print("Sim: Activating Dendritic Cell (Attack)")
    game.attack_card_action(0) # Index 0 is Dendritic
    
    # Check if antigen collected
    dc_card = game.player.deployed_cards[0]
    print(f"Dendritic Collected Antigens: {dc_card.collected_antigens}")
    
    if "Red" in dc_card.collected_antigens:
        print("SUCCESS: Dendritic Cell collected Red Antigen.")
        
        # 4. Train Naive T Cell
        print("Sim: Training Naive T Cell with Red Antigen")
        # Untap Dendritic Cell for testing purposes (simulate next turn)
        game.player.deployed_cards[0].is_tapped = False
        
        # Use activate_card_action to trigger training effect
        # Dendritic (0) trains Naive T (1)
        # Implicit antigen (should pick "Red" from DC)
        game.activate_card_action(0, target_index=1)
        
        t_card = game.player.deployed_cards[1]
        print(f"T Cell Antigen Profile: {t_card.antigen_profile}")
        
        if t_card.antigen_profile == "Red":
            print("SUCCESS: T Cell is now Red-Specific.")
            
            # 5. Activate T Cell (Attack Red)
            print("Sim: Activating Red T Cell")
            game.attack_card_action(1)
            print(f"Board Infection: {game.board.infection_tokens}")
            
            if game.board.infection_tokens["Red"] < 3: # Started 5, DC took 2, T took 2?
                 print("SUCCESS: Red T Cell attacked Red tokens.")
        else:
            print("FAILURE: T Cell did not get trained.")
    else:
        print("FAILURE: Dendritic Cell did not collect antigen.")

import argparse
import os
import random

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run different game scenarios.")
    parser.add_argument("--scenario", type=str, default="antigen_test",
                        help="Choose scenario: 'simulation' or 'antigen_test'. Default is 'antigen_test'.")
    parser.add_argument("--turns", type=int, default=3,
                        help="Number of turns for the 'simulation' scenario. Default is 3.")
    args = parser.parse_args()

    if args.scenario == "simulation":
        print(f"\n=== Running Simulation Scenario for {args.turns} turns ===")
        run_simulation(args.turns)
    elif args.scenario == "antigen_test":
        print("\n=== Running Antigen Test Scenario ===")
        run_antigen_test_scenario()
    else:
        print(f"Unknown scenario: {args.scenario}. Please choose 'simulation' or 'antigen_test'.")
