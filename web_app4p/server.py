from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import os
import sys

# Add parent directory to path for engine4p import
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine4p.game import Game
from engine4p.models import Board, Player, Deck, Card, ImmuneCard, PathogenCard


app = FastAPI(title="Immunity 4-Player Game")

# Enable CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Game Instance
GAME_INSTANCE: Optional[Game] = None

def get_game() -> Game:
    global GAME_INSTANCE
    if GAME_INSTANCE is None:
        # Initialize game with default paths
        base_path = os.path.dirname(os.path.abspath(__file__))
        # Get the path to the parent directory (where CSVs are)
        parent_path = os.path.dirname(base_path)
        immune_csv = os.path.join(parent_path, "Immunity_immune_cards_V2.csv")
        pathogen_csv = os.path.join(parent_path, "Immunity_pathogen_cards_V2.csv")
        
        GAME_INSTANCE = Game(immune_csv, pathogen_csv)
        GAME_INSTANCE.start_game()
        GAME_INSTANCE.immune_phase_start()
    return GAME_INSTANCE

class ActionRequest(BaseModel):
    index: Optional[int] = None
    target_index: Optional[int] = None
    target_player_index: Optional[int] = None  # NEW: For cross-player targeting
    antigen: Optional[str] = None

@app.get("/state")
def get_state():
    """Returns full game state for all 4 players."""
    game = get_game()
    return game.get_state()

@app.post("/reset")
def reset_game():
    """Resets the game to initial state."""
    global GAME_INSTANCE
    GAME_INSTANCE = None
    get_game()
    return {"message": "Game reset"}

@app.post("/action/buy")
def buy_card(action: ActionRequest):
    """Current player buys a card from the shop."""
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.buy_card_action(action.index)
    return {"message": "Action processed", "current_player": game.current_player.name}

@app.post("/action/deploy")
def deploy_card(action: ActionRequest):
    """Current player deploys a card from their hand."""
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.deploy_card_action(action.index)
    return {"message": "Action processed", "current_player": game.current_player.name}

@app.post("/action/activate")
def activate_card(action: ActionRequest):
    """Current player activates a deployed card's ability."""
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.activate_card_action(
        action.index, 
        target_index=action.target_index, 
        antigen=action.antigen,
        target_player_index=action.target_player_index
    )
    return {"message": "Action processed", "current_player": game.current_player.name}

@app.post("/action/attack")
def attack_card(action: ActionRequest):
    """Current player uses a deployed card to attack infection tokens."""
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.attack_card_action(action.index)
    return {"message": "Action processed", "current_player": game.current_player.name}

@app.post("/action/pass")
def pass_turn():
    """
    End current player's turn:
    1. Trigger Pathogen Phase
    2. Advance to next player
    3. Start next player's Immune Phase
    """
    game = get_game()
    
    # End Immune Phase -> Pathogen Phase
    game.pathogen_phase()
    
    if not game.game_over:
        # Advance to next player
        game.next_turn()
        # Start next player's Immune Phase
        game.immune_phase_start()
        
    return {
        "message": "Turn passed",
        "current_player": game.current_player.name,
        "current_player_index": game.current_player_index,
        "game_over": game.game_over
    }

@app.get("/players")
def get_players():
    """Returns summary of all players."""
    game = get_game()
    return {
        "players": [
            {
                "index": i,
                "name": p.name,
                "hand_size": len(p.hand),
                "deployed_count": len(p.deployed_cards),
                "cytokines": p.cytokines,
                "actions_remaining": p.actions_remaining,
                "is_current": i == game.current_player_index
            }
            for i, p in enumerate(game.players)
        ],
        "current_player_index": game.current_player_index
    }

@app.get("/player/{player_index}")
def get_player(player_index: int):
    """Returns detailed state for a specific player."""
    game = get_game()
    if not (0 <= player_index < len(game.players)):
        raise HTTPException(status_code=400, detail="Invalid player index")
    
    return game.players[player_index].to_dict()

@app.get("/all_deployed")
def get_all_deployed():
    """Returns all deployed cards across all players (for cross-player targeting)."""
    game = get_game()
    all_cards = game.get_all_deployed_cards()
    return {
        "cards": [
            {
                "global_index": idx,
                "player_name": player.name,
                "player_index": game.players.index(player),
                "card": card.to_dict()
            }
            for idx, player, card in all_cards
        ]
    }

@app.post("/debug/setup")
def debug_setup():
    """Debug: Setup specific cards for testing."""
    global GAME_INSTANCE
    reset_game()
    game = get_game()
    
    # Clear Player 1's hand
    game.players[0].hand = []
    
    # Helper to find and add card to a specific player
    def add_card_to_player(name_part, player_index):
        for card in game.immune_deck.cards:
            if name_part.lower() in card.name.lower():
                game.immune_deck.cards.remove(card)
                game.players[player_index].hand.append(card)
                return True
        return False
        
    # Player 1 gets trainer cards (APC)
    add_card_to_player("Dendritic Cell", 0)
    add_card_to_player("Basic Macrophage", 0)
    
    # Player 2 gets trainee cards (T Cells)
    add_card_to_player("Cytotoxic T Cell", 1)
    add_card_to_player("Helper T Cell", 1)
    
    # Player 3 gets B Cells
    add_card_to_player("Novice B Cell", 2)
    add_card_to_player("Novice B Cell", 2)
    
    # Player 4 gets support
    add_card_to_player("Natural Killer", 3)
    add_card_to_player("ILC1", 3)
    
    # Give all players cytokines
    for player in game.players:
        player.cytokines = 10
    
    return {"message": "Debug setup complete - 4 players with specific cards"}

# Serve static files
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
