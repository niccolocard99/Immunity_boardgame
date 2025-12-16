from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import os
import sys

# Add current directory to path to ensure imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from engine_v2.game import Game
from engine_v2.models import Board, Player, Deck, Card, ImmuneCard, PathogenCard




app = FastAPI()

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
        # Get the path to the parent directory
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
    antigen: Optional[str] = None

@app.get("/state")
def get_state():
    game = get_game()
    return {
        "board": game.board.to_dict(),
        "player": game.player.to_dict(),
        "shop": [c.to_dict() for c in game.shop],
        "logs": game.logs[-20:], # Return last 20 logs
        "game_over": game.game_over,
        "win": game.win
    }

@app.post("/reset")
def reset_game():
    global GAME_INSTANCE
    GAME_INSTANCE = None
    get_game()
    return {"message": "Game reset"}

@app.post("/action/buy")
def buy_card(action: ActionRequest):
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    # Capture logs length to check for new logs or errors? 
    # For now, just call the method. The game logs errors internally.
    # Ideally, the game methods should return success/failure or raise exceptions.
    # But the current engine prints/logs. We rely on the client to poll state/logs.
    
    game.buy_card_action(action.index)
    return {"message": "Action processed"}

@app.post("/action/deploy")
def deploy_card(action: ActionRequest):
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.deploy_card_action(action.index)
    return {"message": "Action processed"}

@app.post("/action/activate")
def activate_card(action: ActionRequest):
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.activate_card_action(action.index, target_index=action.target_index, antigen=action.antigen)
    return {"message": "Action processed"}

@app.post("/action/attack")
def attack_card(action: ActionRequest):
    game = get_game()
    if action.index is None:
        raise HTTPException(status_code=400, detail="Index required")
    
    game.attack_card_action(action.index)
    return {"message": "Action processed"}

@app.post("/action/pass")
def pass_turn():
    game = get_game()
    # End Immune Phase
    # The game loop in main.py was: Immune Phase -> Pathogen Phase.
    # Here we are event driven.
    # "Pass" means end Immune Phase, trigger Pathogen Phase, then start new Immune Phase.
    
    game.pathogen_phase()
    
    if not game.game_over:
        game.board.turn += 1
        game.immune_phase_start()
        
    return {"message": "Turn passed"}

@app.post("/debug/setup")
def debug_setup():
    global GAME_INSTANCE
    # Reset and start
    reset_game()
    game = get_game()
    
    # Clear hand
    game.player.hand = []
    
    # Helper to find and add card
    def add_card(name_part):
        for card in game.immune_deck.cards:
            if name_part.lower() in card.name.lower():
                game.immune_deck.cards.remove(card)
                game.player.hand.append(card)
                return
        # If not in deck, check discard? Or just ignore (should be in deck at start)
        
    add_card("Dendritic Cell")
    add_card("Cytotoxic T Cell")
    add_card("Helper T Cell")
    add_card("Novice B Cell") # Assuming this is the B Cell
    
    # Also give some cytokines to play them
    game.player.cytokines = 10
    
    return {"message": "Debug setup complete"}

# Serve static files
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
