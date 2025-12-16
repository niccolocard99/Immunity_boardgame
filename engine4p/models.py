import random
from typing import List, Dict, Optional, Any

class Card:
    def __init__(self, name: str, card_type: str, effect_text: str, script: str = ""):
        self.name = name
        self.card_type = card_type
        self.effect_text = effect_text
        self.script = script

    def __repr__(self):
        return f"<{self.card_type}: {self.name}>"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "card_type": self.card_type,
            "effect_text": self.effect_text,
            "script": self.script
        }

    def resolve(self, game: 'Game', context: str = "activation", **kwargs) -> bool:
        """
        Executes the card's effect.
        1. Checks for hardcoded python effect in effects.py
        2. Parses and executes the DSL script.
        """
        # 1. Check Python Registry (Complex Logic)
        from .effects import EFFECT_REGISTRY
        if self.name in EFFECT_REGISTRY:
            result = EFFECT_REGISTRY[self.name](game, self, context, **kwargs)
            # Only return True if the effect explicitly returned True
            # This allows effects to signal they handled a special case (like buying)
            return result == True

        # 2. Parse Script (Simple Logic)
        if not self.script:
            return False
            
        # Script Format: "COMMAND:PARAM; COMMAND:PARAM"
        # Example: "REMOVE_INFECTION:2; GAIN_CYTOKINE:1"
        
        # Only execute script in appropriate context? 
        # For now, let's assume script is for the PRIMARY action (Activation/Resolution).
        # We might need "ON_DEPLOY:REMOVE_INFECTION:2" later.
        if context not in ["activation", "resolution", "deployment"]:
             return False

        actions = self.script.split(';')
        executed = False
        
        for action in actions:
            action = action.strip()
            if not action:
                continue
                
            parts = action.split(':')
            command = parts[0].upper()
            param = parts[1] if len(parts) > 1 else None
            
            # --- DSL COMMANDS ---
            
            if command == "REMOVE_INFECTION":
                amount = int(param) if param else 1
                game.board.remove_infection(amount)
                game.log(f"{self.name}: Removed {amount} infection tokens.")
                executed = True
                
            elif command == "GAIN_CYTOKINE":
                amount = int(param) if param else 1
                # Support target_player for multiplayer context
                target_player = kwargs.get('target_player', game.current_player)
                target_player.gain_cytokine(amount)
                game.log(f"{self.name}: {target_player.name} Gained {amount} Cytokine.")
                executed = True
                
            elif command == "ADD_INFECTION":
                amount = int(param) if param else 1
                game.board.add_infection(amount)
                game.log(f"{self.name}: Added {amount} infection tokens.")
                executed = True
                
            elif command == "PREVENT_SPREAD":
                game.board.flags["Prevent_Spread"] = True
                game.log(f"{self.name}: Prevented infection spread.")
                executed = True
                
            elif command == "BUFF_ATTACK":
                amount = int(param) if param else 1
                game.board.active_buffs["Global_Attack_Boost"] = \
                    game.board.active_buffs.get("Global_Attack_Boost", 0) + amount
                game.log(f"{self.name}: Granted +{amount} Attack Boost.")
                executed = True
                
            elif command == "HEAL":
                amount = int(param) if param else 1
                game.board.damage = max(0, game.board.damage - amount)
                game.log(f"{self.name}: Healed {amount} damage.")
                executed = True
                
            elif command == "DRAW":
                # Not implemented in Player yet, but easy to add
                # game.player.draw_card(game.immune_deck)
                pass

        return executed

class ImmuneCard(Card):
    def __init__(self, name: str, card_type: str, effect_text: str, 
                 cost: int, attack: int, copies: int, sub_type: str = "", script: str = ""):
        super().__init__(name, card_type, effect_text, script)
        self.cost = cost
        self.attack = attack
        self.copies = copies
        self.sub_type = sub_type 
        self.is_tapped = False 

    def __repr__(self):
        return f"<{self.__class__.__name__}: {self.name} ({self.cost} Cyt)>"

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "cost": self.cost,
            "attack": self.attack,
            "copies": self.copies,
            "sub_type": self.sub_type,
            "is_tapped": self.is_tapped,
            "class": self.__class__.__name__
        })
        return data

class APC(ImmuneCard):
    """Antigen Presenting Cell (Macrophage, Dendritic Cell)"""
    def __init__(self, name: str, card_type: str, effect_text: str, 
                 cost: int, attack: int, copies: int, sub_type: str = "", script: str = ""):
        super().__init__(name, card_type, effect_text, cost, attack, copies, sub_type, script)
        self.collected_antigens: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "collected_antigens": self.collected_antigens
        })
        return data

class AdaptiveCell(ImmuneCard):
    """Base for B Cells and T Cells"""
    def __init__(self, name: str, card_type: str, effect_text: str, 
                 cost: int, attack: int, copies: int, sub_type: str = "", script: str = ""):
        super().__init__(name, card_type, effect_text, cost, attack, copies, sub_type, script)
        self.antigen_profile: Optional[str] = None
        self.is_activated = False

    def __repr__(self):
        spec = f" [{self.antigen_profile}]" if self.antigen_profile else ""
        return f"<{self.__class__.__name__}: {self.name} ({self.cost} Cyt){spec}>"

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "antigen_profile": self.antigen_profile,
            "is_activated": self.is_activated
        })
        return data

class BCell(AdaptiveCell):
    pass

class TCell(AdaptiveCell):
    pass

class Cytokine(ImmuneCard):
    pass

class Neutrophil(ImmuneCard):
    pass

class ILC(ImmuneCard):
    pass

class Terrain(ImmuneCard):
    pass

class SpecialCard(ImmuneCard):
    pass

class SupportCard(ImmuneCard):
    pass

class PathogenCard(Card):
    def __init__(self, name: str, card_type: str, effect_text: str,
                 infectivity_mod: int, gravity_mod: int, 
                 simulation_effect: str, pathogen_type: str):
        # Map simulation_effect to script for consistency
        # Or keep them separate? The user wants "one column".
        # Let's use simulation_effect AS the script for Pathogens.
        super().__init__(name, card_type, effect_text, script=simulation_effect)
        self.infectivity_mod = infectivity_mod
        self.gravity_mod = gravity_mod
        self.simulation_effect = simulation_effect
        self.pathogen_type = pathogen_type 
        # Default antigen type? Randomly assigned at runtime or fixed?
        # For now, we'll assign it when played if not specified.

    def __repr__(self):
        return f"<Pathogen: {self.name}>"

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "infectivity_mod": self.infectivity_mod,
            "gravity_mod": self.gravity_mod,
            "simulation_effect": self.simulation_effect,
            "pathogen_type": self.pathogen_type
        })
        return data

class Deck:
    def __init__(self, cards: List[Card] = None):
        self.cards = cards if cards else []
        self.discard_pile = []

    def shuffle(self):
        random.shuffle(self.cards)

    def draw(self) -> Optional[Card]:
        if not self.cards:
            if not self.discard_pile:
                return None
            # Reshuffle discard into deck
            self.cards = self.discard_pile
            self.discard_pile = []
            self.shuffle()
        
        return self.cards.pop(0)

    def add_to_discard(self, card: Card):
        self.discard_pile.append(card)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "count": len(self.cards),
            "discard_count": len(self.discard_pile)
        }

class Player:
    def __init__(self, name: str):
        self.name = name
        self.hand: List[ImmuneCard] = []
        self.deployed_cards: List[ImmuneCard] = []
        self.cytokines = 0
        self.actions_remaining = 0
    
    def draw_card(self, deck: Deck):
        card = deck.draw()
        if card and isinstance(card, ImmuneCard):
            self.hand.append(card)
            return card
        return None

    def gain_cytokine(self, amount: int = 1):
        self.cytokines += amount

    def spend_cytokine(self, amount: int) -> bool:
        if self.cytokines >= amount:
            self.cytokines -= amount
            return True
        return False

    def deploy_card(self, card_index: int) -> bool:
        if 0 <= card_index < len(self.hand):
            card = self.hand[card_index]
            # Check cost (assuming deployment cost is 1 cytokine usually, or card.cost?)
            # Rulebook says: "buy cell from shop... require spending cytokine tokens"
            # And "On deployment: Deploy 1 Neutrophil... for free"
            # Let's assume for now buying is separate from deploying, or deploying costs.
            # Rulebook: "At the start of each turn, draw a cytokine card... Most actions, buying cell from shop and activations require spending cytokine tokens"
            # It seems you buy cards to hand, then play them? Or buy directly to play?
            # "Can be bought and played directly for free" suggests buying is the main cost.
            # Let's assume standard cost to PLAY is in the card, or maybe the cost is to ACQUIRE.
            # Re-reading: "Most actions, buying cell from shop and activations require spending cytokine tokens"
            # Let's assume cost is to BUY. Once in hand, maybe deployment is free or costs action?
            # "Play this card from your hand (Free Action)" on Chemokine Signaling.
            # "Can be bought and played directly for free" on Rapid Response Neutrophil.
            
            # Implementation decision: We will handle costs in the Game logic, here just move card.
            self.deployed_cards.append(self.hand.pop(card_index))
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "hand": [c.to_dict() for c in self.hand],
            "deployed_cards": [c.to_dict() for c in self.deployed_cards],
            "cytokines": self.cytokines,
            "actions_remaining": self.actions_remaining
        }

class Board:
    def __init__(self):
        # Infection Tokens: Dict[Color, Count]
        self.infection_tokens: Dict[str, int] = {
            "Red": 0, "Blue": 0, "Green": 0, "Yellow": 0
        }
        self.damage = 0
        self.infectivity = 0 
        self.gravity = 0 
        self.adaptive_responses = 0
        self.max_damage = 50
        self.turn = 1
        
        self.active_buffs: Dict[str, Any] = {} 
        self.flags: Dict[str, Any] = {} 

    @property
    def total_infection(self) -> int:
        return sum(self.infection_tokens.values())

    def add_infection(self, amount: int, color: str = None):
        if self.flags.get("Prevent_Spread", False):
            print("[Board] Infection spread prevented!")
            return
            
        if not color:
            # Randomly distribute if no color specified
            colors = ["Red", "Blue", "Green", "Yellow"]
            for _ in range(amount):
                c = random.choice(colors)
                self.infection_tokens[c] += 1
        else:
            if color in self.infection_tokens:
                self.infection_tokens[color] += 1

    def remove_infection(self, amount: int, color: str = None) -> int:
        """
        Removes infection tokens.
        If color is specified, removes only that color.
        If color is None, removes from highest count first.
        Returns total removed.
        """
        removed_count = 0
        if color:
            if color in self.infection_tokens:
                available = self.infection_tokens[color]
                to_remove = min(available, amount)
                self.infection_tokens[color] -= to_remove
                removed_count = to_remove
        else:
            # Remove from highest piles first
            for _ in range(amount):
                # Find color with max tokens
                max_color = max(self.infection_tokens, key=self.infection_tokens.get)
                if self.infection_tokens[max_color] > 0:
                    self.infection_tokens[max_color] -= 1
                    removed_count += 1
                else:
                    break
        return removed_count
        
    def take_damage(self, infection: int, gravity: int):
        # Check for damage reduction
        reduction = self.active_buffs.get("Damage_Reduction", 0)
        amount = max(0, (infection * gravity) - reduction)
        self.damage += amount

    def to_dict(self) -> Dict[str, Any]:
        return {
            "infection_tokens": self.infection_tokens,
            "total_infection": self.total_infection,
            "damage": self.damage,
            "max_damage": self.max_damage,
            "infectivity": self.infectivity,
            "gravity": self.gravity,
            "adaptive_responses": self.adaptive_responses,
            "turn": self.turn,
            "active_buffs": self.active_buffs,
            "flags": self.flags
        }
