import random
from typing import List, Optional
from .models import Board, Deck, Player, ImmuneCard, PathogenCard, BCell, TCell, APC, Cytokine, AdaptiveCell
from .data_loader import load_immune_cards, load_pathogen_cards

NUM_PLAYERS = 4

class Game:
    def __init__(self, immune_cards_path: str, pathogen_cards_path: str, num_players: int = NUM_PLAYERS):
        self.board = Board()
        
        # 4-Player Support: Create a list of players
        self.players: List[Player] = [Player(f"Player {i+1}") for i in range(num_players)]
        self.current_player_index = 0
        
        # Debug flag to disable game over (for testing high damage scenarios)
        self.debug_no_game_over = True # Set to False for normal gameplay
        
        # Load and setup decks (shared)
        immune_cards, cytokine_cards = load_immune_cards(immune_cards_path)
        self.immune_deck = Deck(immune_cards)
        self.immune_deck.shuffle()
        
        self.cytokine_deck = Deck(cytokine_cards)
        self.cytokine_deck.shuffle()
        
        pathogen_cards = load_pathogen_cards(pathogen_cards_path)
        self.pathogen_deck = Deck(pathogen_cards)
        self.pathogen_deck.shuffle()
        
        self.shop: List[ImmuneCard] = []
        self.shop_size = 5
        
        self.game_over = False
        self.win = False
        self.logs = []

    @property
    def current_player(self) -> Player:
        """Returns the player whose turn it currently is."""
        return self.players[self.current_player_index]

    # Backwards compatibility alias
    @property
    def player(self) -> Player:
        """Backwards compatibility: returns the current player."""
        return self.current_player

    def log(self, message: str):
        self.logs.append(message)
        print(f"[GAME] {message}")

    def start_game(self, initial_infectivity: Optional[int] = 2, initial_gravity: Optional[int] = 1):
        self.log("Starting Immunity Game (4 Players)...")
        
        # Setup: Roll die for initial infection
        initial_infection = random.randint(1, 6)
        self.board.add_infection(initial_infection)
        
        # Setup: infectivity and gravity
        self.board.infectivity = initial_infectivity if initial_infectivity is not None else 2
        self.board.gravity = initial_gravity if initial_gravity is not None else 1
        self.log(f"Setup: Rolled {initial_infection}. Added {initial_infection} infection tokens.")
        
        # Initial draw: Each player draws 3 cards
        for player in self.players:
            for _ in range(3):
                player.draw_card(self.immune_deck)
            self.log(f"{player.name} drew 3 cards. Hand size: {len(player.hand)}")
        
        # Initial infection damage
        if self.board.total_infection > 0:
            current_gravity = self.board.gravity
            current_tokens = self.board.total_infection
            self.board.take_damage(current_tokens, current_gravity)
            self.log(f"Infection deals {current_tokens * current_gravity} damage. Total Damage: {self.board.damage}/{self.board.max_damage}")

        # Fill Shop
        self.refill_shop()
        
        self.log(f"Game Started. Infection: {self.board.total_infection} {self.board.infection_tokens}")
        self.log(f"It is now {self.current_player.name}'s turn.")

    def refill_shop(self):
        # Clear existing cards in the shop
        self.shop.clear()
        # Draw completely new cards up to shop_size
        while len(self.shop) < self.shop_size:
            card = self.immune_deck.draw()
            if card:
                self.shop.append(card)
            else:
                self.log("Immune deck is empty, shop not fully refilled.")
                break

    def draw_and_resolve_cytokine_card(self, player: Player = None):
        """
        Draws a cytokine card and resolves its effect FOR A SPECIFIC PLAYER.
        If player is not specified, defaults to the current player.
        If the card has no effect, defaults to gaining 1 cytokine.
        If the cytokine deck is empty, logs a warning.
        """
        target_player = player or self.current_player
        
        cytokine_card = self.cytokine_deck.draw()
        if cytokine_card:
            # Use effect system for Cytokines
            # Pass the target_player to the resolve context
            if not cytokine_card.resolve(self, context="draw", target_player=target_player):
                 target_player.gain_cytokine(1)
                 self.log(f"Cytokine Card: {cytokine_card.name} - {target_player.name} Gained 1 Cytokine (Default).")
        else:
            self.log("Cytokine deck empty! Reshuffling...")
            
        self.log(f"{target_player.name} Cytokines: {target_player.cytokines}")

    def pathogen_phase(self):
        self.log(f"--- Pathogen Phase (After {self.current_player.name}'s Turn) ---")
        card = self.pathogen_deck.draw()
        if not card:
            self.log("Pathogen deck empty!")
            return

        self.log(f"Pathogen strikes: {card.name}")
        self.log(f"Effect: {card.effect_text}")
        
        # Apply base modifiers
        self.board.infectivity += card.infectivity_mod
        self.board.gravity += card.gravity_mod
        
        # Resolve Effect (New System: Python + DSL)
        card.resolve(self, context="resolution")
        
        # Standard Rule: Place tokens equal to Infectivity
        # Check for prevention
        if self.board.flags.get("Prevent_Spread", False):
            self.log("Infection spread prevented by active effect!")
        else:
            tokens_to_add = max(0, self.board.infectivity)
            self.board.add_infection(tokens_to_add)
            self.log(f"Pathogen Spread: Added {tokens_to_add} tokens (Infectivity level).")
        
        # Check damage
        total_tokens = self.board.total_infection
        if total_tokens > 0:
            current_gravity = self.board.gravity
            self.board.take_damage(total_tokens, current_gravity)
            self.log(f"Infection deals {total_tokens * current_gravity} damage. Total Damage: {self.board.damage}/{self.board.max_damage}")
        
        self.check_game_over()

    def next_turn(self):
        """Advances the game to the next player's turn."""
        self.board.turn += 1
        self.current_player_index = (self.current_player_index + 1) % len(self.players)
        self.log(f"--- Turn {self.board.turn}: {self.current_player.name}'s Turn ---")

    def immune_phase_start(self):
        self.log(f"--- {self.current_player.name}'s Immune System Phase ---")
        
        # Reset Turn State (flags are per-round, not per-player?)
        # For now, let's reset flags each player turn for simplicity.
        self.board.flags = {}
        
        self.current_player.actions_remaining = 3
        self.log(f"Actions Remaining: {self.current_player.actions_remaining}")
        
        # Refill shop (once per player turn as per user comment)
        self.refill_shop()
        
        # Draw Cytokine Card for current player
        self.draw_and_resolve_cytokine_card(self.current_player)
        
        # Untap current player's cards
        for card in self.current_player.deployed_cards:
            card.is_tapped = False

    def check_action_cost(self) -> bool:
        if self.current_player.actions_remaining > 0:
            self.current_player.actions_remaining -= 1
            return True
        else:
            self.log("No actions remaining!")
            return False

    def buy_card_action(self, shop_index: int):
        if not self.check_action_cost():
            return
        

        if not (0 <= shop_index < len(self.shop)):
            self.log("Invalid shop index.")
            self.current_player.actions_remaining += 1 # Refund action
            return

        card = self.shop[shop_index]
        
        # Check for special buying effects (e.g., Rapid Response Neutrophil)
        # Pass the card and shop_index so effects can handle the purchase
        special_handled = card.resolve(self, context="buying", shop_index=shop_index)
        
        if special_handled:
            # Effect handled the entire purchase (e.g., bought for free and deployed)
            return
        
        # Normal purchase flow
        cost = card.cost
        
        if self.current_player.spend_cytokine(cost):
            purchased_card = self.shop.pop(shop_index)
            self.current_player.hand.append(purchased_card)
            self.log(f"{self.current_player.name} Bought {card.name} for {cost} Cytokine. Actions left: {self.current_player.actions_remaining}")
        else:
            self.log(f"Not enough Cytokines to buy {card.name}. Cost: {cost}, Available: {self.current_player.cytokines}")
            self.current_player.actions_remaining += 1 # Refund action

    def deploy_card_action(self, hand_index: int):
        if not self.check_action_cost():
            return

        if not (0 <= hand_index < len(self.current_player.hand)):
            self.log("Invalid card index.")
            self.current_player.actions_remaining += 1
            return

        card = self.current_player.hand[hand_index]
        self.current_player.deployed_cards.append(self.current_player.hand.pop(hand_index))
        self.log(f"{self.current_player.name} Deployed {card.name} (Free). Actions left: {self.current_player.actions_remaining}")
        
        # Trigger "On deployment" effects
        card.resolve(self, context="deployment")

    def activate_card_action(self, deployed_index: int, target_index: int = None, antigen: str = None, target_player_index: int = None) -> bool:
        """
        Attempts to activate the card's effect (Ability).
        target_player_index can be used for cross-player interactions (e.g., training another player's card).
        Returns True if an effect was successfully resolved (and action consumed).
        Returns False if no effect was resolved (action NOT consumed, unless logic changes).
        """
        if not (0 <= deployed_index < len(self.current_player.deployed_cards)):
            self.log("Invalid card index.")
            return False

        card = self.current_player.deployed_cards[deployed_index]
        
        if card.is_tapped:
            self.log(f"{card.name} is already exhausted.")
            return False

        if not self.check_action_cost():
            return False

        # Trigger activation effect
        # Pass optional target and antigen to the effect, along with target_player_index
        handled = card.resolve(self, context="activation", target_index=target_index, antigen=antigen, target_player_index=target_player_index)
        
        if handled:
            card.is_tapped = True
            self.log(f"{self.current_player.name} Activated {card.name}. Actions left: {self.current_player.actions_remaining}")
            return True
        else:
            self.current_player.actions_remaining += 1
            return False

    def attack_card_action(self, deployed_index: int):
        """
        Uses the card to attack infection tokens.
        """
        if not self.check_action_cost():
            return

        if not (0 <= deployed_index < len(self.current_player.deployed_cards)):
            self.log("Invalid card index.")
            self.current_player.actions_remaining += 1
            return

        card = self.current_player.deployed_cards[deployed_index]

        if card.is_tapped:
            self.log(f"{card.name} is already exhausted.")
            self.current_player.actions_remaining += 1
            return

        if card.attack > 0:
             # Check for buffs
             bonus = self.board.active_buffs.get("Global_Attack_Boost", 0)
             attack_power = card.attack + bonus
             
             
             is_adaptive = isinstance(card, AdaptiveCell)
             
             removed = 0
             removed_color = None
             
             if is_adaptive:
                 target_color = card.antigen_profile # e.g. "Red"
                 if not target_color:
                     self.log(f"{card.name} is an Adaptive Cell but is NOT activated. Cannot attack.")
                     self.current_player.actions_remaining += 1 # Refund? Or waste action? Let's refund for UX.
                     return
                 
                 # Only remove specific color
                 removed = self.board.remove_infection(attack_power, color=target_color)
                 if removed > 0:
                     removed_color = target_color
                 self.log(f"{card.name} (Specific: {target_color}) attacks! Removed {removed} {target_color} tokens.")
                 
             else:
                 # Innate (Macrophage, Neutrophil) - Attacks any (highest pile)
                 if self.board.total_infection > 0:
                     # Find color with max tokens (this is what remove_infection targets)
                     max_color = max(self.board.infection_tokens, key=self.board.infection_tokens.get)
                     
                     removed = self.board.remove_infection(attack_power)
                     if removed > 0:
                         removed_color = max_color # Approximation: assumes we removed from the max pile
                 
                 self.log(f"{card.name} attacks! Removed {removed} tokens.")

             # Trigger "On Attack" effects (e.g. Antigen Collection)
             # Pass removed_color so effects can decide what to do
             card.resolve(self, context="attack", removed_color=removed_color)

        else:
             self.log(f"{card.name} has no attack power.")
             self.current_player.actions_remaining += 1 # Refund
             return
        
        card.is_tapped = True
        self.log(f"Actions left: {self.current_player.actions_remaining}")

    def get_all_deployed_cards(self) -> List[tuple[int, Player, ImmuneCard]]:
        """Returns a list of (global_index, player, card) for all deployed cards across all players."""
        all_cards = []
        idx = 0
        for player in self.players:
            for card in player.deployed_cards:
                all_cards.append((idx, player, card))
                idx += 1
        return all_cards

    def find_card_owner(self, card: ImmuneCard) -> Optional[Player]:
        """Finds the player who owns the given card (in hand or deployed)."""
        for player in self.players:
            if card in player.hand or card in player.deployed_cards:
                return player
        return None

    def train_card(self, trainer: 'ImmuneCard', trainee: 'ImmuneCard', antigen: str = None) -> bool:
        """
        Logic to transfer antigen from a Trainer (APC/Helper T) to a Trainee (Naive T/B).
        Cross-player training is supported: trainer and trainee can belong to different players.
        Returns True if training was successful.
        """
        # Validate Trainer/Trainee Compatibility
        # APC -> T Cell
        # Helper T -> B Cell
        
        is_apc = isinstance(trainer, APC) or "Dendritic" in trainer.name or "Macrophage" in trainer.name
        is_helper = "Helper T" in trainer.name
        
        is_t_cell = isinstance(trainee, TCell) or "T Cell" in trainee.name
        is_b_cell = isinstance(trainee, BCell) or "B Cell" in trainee.name
        
        trainer_owner = self.find_card_owner(trainer)
        trainee_owner = self.find_card_owner(trainee)
        
        valid_training = False
        if is_apc and is_t_cell:
            valid_training = True
        elif is_helper and is_b_cell:
            valid_training = True
            
        if not valid_training:
            self.log(f"Invalid Training Pair: {trainer.name} cannot train {trainee.name}.")
            return False

        # Determine antigen to transfer
        if antigen:
            # Safely check collected_antigens and antigen_profile
            collected = getattr(trainer, 'collected_antigens', [])
            profile = getattr(trainer, 'antigen_profile', None)
            
            if antigen not in collected and antigen != profile:
                 self.log(f"{trainer.name} does not have {antigen} antigen.")
                 return False
            transfer_antigen = antigen
        else:
            # Auto-select
            if hasattr(trainer, 'collected_antigens') and trainer.collected_antigens:
                transfer_antigen = trainer.collected_antigens[0]
            elif hasattr(trainer, 'antigen_profile') and trainer.antigen_profile:
                transfer_antigen = trainer.antigen_profile
            else:
                self.log(f"{trainer.name} has no antigen to share.")
                return False
            
        # Set profile
        trainee.antigen_profile = transfer_antigen
        owner_info = ""
        if trainer_owner and trainee_owner and trainer_owner != trainee_owner:
            owner_info = f" ({trainer_owner.name} -> {trainee_owner.name})"
        self.log(f"{trainer.name} trained {trainee.name} on {transfer_antigen} Antigen!{owner_info}")
        
        return True

    def check_game_over(self):
        if self.debug_no_game_over:
            if self.board.damage >= self.board.max_damage:
                self.log(f"DEBUG: Game would be over (Damage: {self.board.damage}), but debug_no_game_over is True.")
            return
            
        if self.board.damage >= self.board.max_damage:
            self.game_over = True
            self.win = False
            self.log("GAME OVER: The infection has overwhelmed the body.")
        elif self.board.adaptive_responses >= 4:
            self.game_over = True
            self.win = True
            self.log("VICTORY: The immune system has developed sufficient adaptive responses!")

    def get_state(self) -> dict:
        """Returns the full game state as a dictionary, suitable for JSON serialization."""
        return {
            "board": self.board.to_dict(),
            "players": [p.to_dict() for p in self.players],
            "current_player_index": self.current_player_index,
            "current_player_name": self.current_player.name,
            "shop": [c.to_dict() for c in self.shop],
            "immune_deck": self.immune_deck.to_dict(),
            "pathogen_deck": self.pathogen_deck.to_dict(),
            "cytokine_deck": self.cytokine_deck.to_dict(),
            "game_over": self.game_over,
            "win": self.win,
            "logs": self.logs[-20:] # Last 20 logs
        }
