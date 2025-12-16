import random
from typing import List, Optional
from .models import Board, Deck, Player, ImmuneCard, PathogenCard, BCell, TCell, APC, Cytokine, AdaptiveCell
from .data_loader import load_immune_cards, load_pathogen_cards

class Game:
    def __init__(self, immune_cards_path: str, pathogen_cards_path: str):
        self.board = Board()
        self.player = Player("Player 1")
        
        # Load and setup decks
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

    def log(self, message: str):
        self.logs.append(message)
        print(f"[GAME] {message}")

    def start_game(self, initial_infectivity: Optional[int] = 2, initial_gravity: Optional[int] = 1):
        self.log("Starting Immunity Game...")
        
        # Setup: Roll die for initial infection
        initial_infection = random.randint(1, 6)
        self.board.add_infection(initial_infection)
        self.log("Starting Immunity Game...")
        
        # Setup: Roll die for initial infection, infectivity, and gravity if not provided
        self.board.infectivity = initial_infectivity if initial_infectivity is not None else 2
        self.board.gravity = initial_gravity if initial_gravity is not None else 1
        self.log(f"Setup: Rolled {initial_infection}. Added {initial_infection} infection tokens.")
        #print how many cytokines the player has
        self.log(f"Player Cytokines: {self.player.cytokines}")  
        # Initial draw (Hand) 3 cards ? 
        for _ in range(3):
            self.player.draw_card(self.immune_deck)
        #draw one Cytokine Card
        # self.draw_and_resolve_cytokine_card()
        self.log(f"Player Cytokines: {self.player.cytokines}")  
        if self.board.total_infection > 0:
            current_gravity = self.board.gravity
            current_tokens = self.board.total_infection
            print(current_tokens * current_gravity)
            self.board.take_damage(current_tokens, current_gravity)
            self.log(f"Infection deals {current_tokens * current_gravity} damage. Total Damage: {self.board.damage}/{self.board.max_damage}")

        
        # Fill Shop
        self.refill_shop()
        
        self.log(f"Game Started. Infection: {self.board.total_infection} {self.board.infection_tokens}")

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

    def draw_and_resolve_cytokine_card(self):
        """
        Draws a cytokine card and resolves its effect.
        If the card has no effect, defaults to gaining 1 cytokine.
        If the cytokine deck is empty, logs a warning.
        """
        cytokine_card = self.cytokine_deck.draw()
        if cytokine_card:
            # Use effect system for Cytokines
            # If no script/effect, default to Gain 1 is handled in resolve?
            # Actually Card.resolve returns False if no script/effect.
            # We should handle default here or in resolve.
            # Let's handle default here if resolve returns False.
            if not cytokine_card.resolve(self, context="draw"):
                 self.player.gain_cytokine(1)
                 self.log(f"Cytokine Card: {cytokine_card.name} - Gained 1 Cytokine (Default).")
        else:
            self.log("Cytokine deck empty! Reshuffling...")
            
        self.log(f"Player Cytokines: {self.player.cytokines}")

    def pathogen_phase(self):
        self.log("--- Pathogen Phase ---")
        card = self.pathogen_deck.draw()
        if not card:
            self.log("Pathogen deck empty!")
            return

        self.log(f"Pathogen strikes: {card.name}")
        self.log(f"Effect: {card.effect_text}")
        
        # Apply base modifiers
        self.board.infectivity += card.infectivity_mod
        self.board.gravity += card.gravity_mod
        
        # Resolve simulation effect (Legacy/Simple)
        # self.resolve_pathogen_effect(card) # Deprecated by Card.resolve
        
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

    def resolve_pathogen_effect(self, card: PathogenCard):
        if not card.simulation_effect:
            return

        effects = card.simulation_effect.split(';')
        for effect in effects:
            parts = effect.strip().split(':')
            key = parts[0]
            val = parts[1] if len(parts) > 1 else None
            
            if key == "ADD_TOKENS":
                count = int(val)
                self.board.add_infection(count)
                self.log(f"Card Effect: Added {count} infection tokens.")
            elif key == "ADD_TOKENS_EQUAL":
                if val == "INFECTIVITY":
                    # This might be redundant if we do it every turn, but some cards might trigger it EXTRA.
                    # "Acute Inflammation: Place Infection tokens equal to the current Infectivity."
                    # This implies an IMMEDIATE extra placement.
                    count = max(0, self.board.infectivity)
                    self.board.add_infection(count)
                    self.log(f"Card Effect: Added {count} infection tokens (equal to Infectivity).")
                elif val == "B_CELLS":
                    count = len([c for c in self.player.deployed_cards if isinstance(c, BCell)])
                    self.board.add_infection(count)
                    self.log(f"Card Effect: Added {count} infection tokens (equal to B Cells).")
            # Add more handlers as needed

    def immune_phase_start(self):
        self.log("--- Immune System Phase ---")
        
        # Reset Turn State
        self.board.flags = {}
        # Keep buffs? Or reset? Usually buffs are "this turn".
        # self.board.active_buffs = {} # lets make the buff infinite
        
        self.player.actions_remaining = 3
        self.log(f"Actions Remaining: {self.player.actions_remaining}")
        
        #refill shop
        self.refill_shop()
        
        # Draw Cytokine Card
        self.draw_and_resolve_cytokine_card()
        
        # Untap cards
        for card in self.player.deployed_cards:
            card.is_tapped = False

    def check_action_cost(self) -> bool:
        if self.player.actions_remaining > 0:
            self.player.actions_remaining -= 1
            return True
        else:
            self.log("No actions remaining!")
            return False

    def buy_card_action(self, shop_index: int):
        if not self.check_action_cost():
            return
        

        if not (0 <= shop_index < len(self.shop)):
            self.log("Invalid shop index.")
            self.player.actions_remaining += 1 # Refund action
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
        
        if self.player.spend_cytokine(cost):
            purchased_card = self.shop.pop(shop_index)
            self.player.hand.append(purchased_card)
            self.log(f"Bought {card.name} for {cost} Cytokine. Actions left: {self.player.actions_remaining}")
        else:
            self.log(f"Not enough Cytokines to buy {card.name}. Cost: {cost}, Available: {self.player.cytokines}")
            self.player.actions_remaining += 1 # Refund action

    def deploy_card_action(self, hand_index: int):
        if not self.check_action_cost():
            return

        if not (0 <= hand_index < len(self.player.hand)):
            self.log("Invalid card index.")
            self.player.actions_remaining += 1
            return

        card = self.player.hand[hand_index]
        self.player.deployed_cards.append(self.player.hand.pop(hand_index))
        self.log(f"Deployed {card.name} (Free). Actions left: {self.player.actions_remaining}")
        
        # Trigger "On deployment" effects
        card.resolve(self, context="deployment")

    def activate_card_action(self, deployed_index: int, target_index: int = None, antigen: str = None) -> bool:
        """
        Attempts to activate the card's effect (Ability).
        Returns True if an effect was successfully resolved (and action consumed).
        Returns False if no effect was resolved (action NOT consumed, unless logic changes).
        """
        if not (0 <= deployed_index < len(self.player.deployed_cards)):
            self.log("Invalid card index.")
            return False

        card = self.player.deployed_cards[deployed_index]
        
        if card.is_tapped:
            self.log(f"{card.name} is already exhausted.")
            return False

        # Check action cost BEFORE resolving? 
        # Or check if it HAS an effect first?
        # Let's check cost first.
        if not self.check_action_cost():
            return False

        # Trigger activation effect
        # Use the new Card.resolve method which handles both Python effects and DSL scripts
        # Pass optional target and antigen to the effect
        handled = card.resolve(self, context="activation", target_index=target_index, antigen=antigen)
        
        if handled:
            card.is_tapped = True
            self.log(f"Activated {card.name}. Actions left: {self.player.actions_remaining}")
            return True
        else:
            # Refund action if no effect was resolved?
            # The previous logic consumed action even if "no effect implemented" but logged it.
            # New logic: If no effect, we return False so the caller can try Attack.
            self.player.actions_remaining += 1
            # self.log(f"{card.name} has no activation effect.")
            return False

    def attack_card_action(self, deployed_index: int):
        """
        Uses the card to attack infection tokens.
        """
        if not self.check_action_cost():
            return

        if not (0 <= deployed_index < len(self.player.deployed_cards)):
            self.log("Invalid card index.")
            self.player.actions_remaining += 1
            return

        card = self.player.deployed_cards[deployed_index]

        if card.is_tapped:
            self.log(f"{card.name} is already exhausted.")
            self.player.actions_remaining += 1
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
                     self.player.actions_remaining += 1 # Refund? Or waste action? Let's refund for UX.
                     return
                 
                 # Only remove specific color
                 removed = self.board.remove_infection(attack_power, color=target_color)
                 if removed > 0:
                     removed_color = target_color
                 self.log(f"{card.name} (Specific: {target_color}) attacks! Removed {removed} {target_color} tokens.")
                 
             else:
                 # Innate (Macrophage, Neutrophil) - Attacks any (highest pile)
                 # We need to know WHAT was removed to allow collection (if effect exists)
                 
                 # To do this correctly, we should peek or modify remove_infection to return the color.
                 # For now, let's peek at the highest pile, as that's what remove_infection targets.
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
             self.player.actions_remaining += 1 # Refund
             return
        
        card.is_tapped = True
        self.log(f"Actions left: {self.player.actions_remaining}")

    def train_card(self, trainer: 'ImmuneCard', trainee: 'ImmuneCard', antigen: str = None) -> bool:
        """
        Logic to transfer antigen from a Trainer (APC/Helper T) to a Trainee (Naive T/B).
        Returns True if training was successful.
        """
        # Validate Trainer/Trainee Compatibility
        # APC -> T Cell
        # Helper T -> B Cell
        
        is_apc = isinstance(trainer, APC) or "Dendritic" in trainer.name or "Macrophage" in trainer.name
        is_helper = "Helper T" in trainer.name
        
        is_t_cell = isinstance(trainee, TCell) or "T Cell" in trainee.name
        is_b_cell = isinstance(trainee, BCell) or "B Cell" in trainee.name
        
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
        self.log(f"{trainer.name} trained {trainee.name} on {transfer_antigen} Antigen!")
        
        return True

    def check_game_over(self):
        if self.board.damage >= self.board.max_damage:
            self.game_over = True
            self.win = False
            self.log("GAME OVER: The infection has overwhelmed the body.")
        elif self.board.adaptive_responses >= 4:
            self.game_over = True
            self.win = True
            self.log("VICTORY: The immune system has developed sufficient adaptive responses!")
