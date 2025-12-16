from typing import TYPE_CHECKING, Dict, Callable, Any, Optional
if TYPE_CHECKING:
    from .game import Game
    from .models import ImmuneCard, PathogenCard

# --- Helper Functions ---

def get_deployed_count(game: 'Game', sub_type: str) -> int:
    return len([c for c in game.current_player.deployed_cards if sub_type in c.sub_type])

def has_deployed(game: 'Game', name_part: str) -> bool:
    return any(name_part in c.name for c in game.current_player.deployed_cards)

# --- Immune Card Effects ---

def effect_chemokine_signaling(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "deployment":
        # "Play this card from your hand (Free Action)" -> Refund action
        # "Gain control..." -> Single player: Refund action + Draw 1?
        game.log("Chemokine Signaling: Action refunded (Free Action).")
        game.current_player.actions_remaining += 1

def effect_novice_b_cell(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Mitosis: if cell is already activated, you may pay 1 cytokine to 2x its attack vs antigen"
        if card.is_activated:
            if game.current_player.spend_cytokine(1):
                card.attack *= 2
                game.log(f"Novice B Cell: Mitosis activated! Attack is now {card.attack}.")
            else:
                game.log("Novice B Cell: Need 1 Cytokine to activate Mitosis.")

def effect_cytokine_network(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "deployment":
        # "Allow another player to immediately play..." -> Single player: Deploy another card free?
        if game.current_player.hand:
            # Deploy random or first? Let's just give an action.
            game.current_player.actions_remaining += 1
            game.log("Cytokine Network: Granted extra action (Simulating 'play another card').")

def effect_rapid_response_neutrophil(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "buying":
        # "Can be bought and played directly for free"
        # Remove from shop, deploy directly, no cost
        shop_index = kwargs.get("shop_index")
        if shop_index is not None:
            purchased_card = game.shop.pop(shop_index)
            game.current_player.deployed_cards.append(purchased_card)
            game.log(f"Rapid Response Neutrophil: Bought for FREE and deployed immediately!")
            return True  # Signal that we handled the purchase
    return False

def effect_antibody_coating(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "deployment":
        # "Removing an Antigen targeted by an activated B cell, cost 0.5x..."
        # Global buff: B Cells are more effective?
        # Let's say: B Cells remove +1 token.
        game.board.active_buffs["B_Cell_Boost"] = 1
        game.log("Antibody Coating: B Cells gain +1 Attack.")

def effect_dendritic_cell(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "When removing Infection tokens, can collect and present antigen"
    if context == "attack":
        removed_color = kwargs.get("removed_color")
        if removed_color:
             # Collect it!
             card.collected_antigens.append(removed_color)
             game.log(f"{card.name} collected {removed_color} Antigen.")
    elif context == "activation":
        # "Present collected antigen to a Helper T cell or CD8+"
        target_index = kwargs.get("target_index")
        antigen = kwargs.get("antigen")
        
        if target_index is not None:
            if 0 <= target_index < len(game.current_player.deployed_cards):
                target_card = game.current_player.deployed_cards[target_index]
                game.train_card(card, target_card, antigen)
                game.log(f"Dendritic Cell trained {target_card.name} on {antigen} Antigen.")
            else:
                game.log("Invalid target index for training.")
        else:
             game.log("Dendritic Cell activation requires a target index to train.")


def effect_natural_killer(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Remove 2 Infection tokens. If pathogen is a virus, remove 3 instead"
        # How do we know pathogen type? Board doesn't track "Current Pathogen Type".
        # We'll assume base 2, maybe 3 if we add that state later.
        amount = 3 if game.board.flags.get("Virus_Present") else 2
        removed = game.board.remove_infection(amount)
        game.log(f"Natural Killer Cell: Removed {removed} tokens.")

def effect_interferon_burst(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Prevent the spread of Infection tokens for 1 round"
        game.board.flags["Prevent_Spread"] = True
        game.log("Interferon Burst: Infection spread prevented next turn.")

def effect_helper_t_cell(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Effect 1: activate a B cell. Effect 2: produce a cytokine"
        # Gain cytokine
        game.current_player.gain_cytokine(1)
        
        # Training Logic (if target provided)
        target_index = kwargs.get("target_index")
        antigen = kwargs.get("antigen")
        
        if target_index is not None:
             if 0 <= target_index < len(game.current_player.deployed_cards):
                target_card = game.current_player.deployed_cards[target_index]
                # Helper T can train B Cells (and maybe others?)
                game.train_card(card, target_card, antigen)
        
        # Reactivate a B Cell (Legacy effect? Or part of training?)
        # "Effect 1: activate a B cell" -> Could mean untap?
        # Let's keep the untap logic as well for now, or maybe training IS the activation?
        # If we trained, maybe we don't untap random ones.
        # Let's keep the old logic as a fallback or secondary effect.
        
        if target_index is None:
            # Fallback: Reactivate a B Cell if no target specified for training
            for c in game.current_player.deployed_cards:
                if "B Cell" in c.sub_type and c.is_tapped:
                    c.is_tapped = False
                    game.log(f"Helper T Cell reactivated {c.name}.")
                    break
        
        game.log("Helper T Cell produced 1 Cytokine.")

def effect_cytotoxic_t_cell(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Produce a IFN y per turn - Win condintion X antigen"
        # Gain cytokine (IFN-y logic?)
        game.current_player.gain_cytokine(1)
        # Attack
        removed = game.board.remove_infection(4, color=card.antigen_profile)
        game.log(f"Cytotoxic T Cell attacks! Removed {removed} tokens.")

def effect_regulatory_t_cell(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        # "Heal 2 damage OR roll the dice to negate a pathogen effect"
        # Always heal 2 for now
        game.board.damage = max(0, game.board.damage - 2)
        game.log("Regulatory T Cell healed 2 damage.")

def effect_mucous_membrane(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Once per round, remove 1 Infection token here for free."
    # Trigger on turn start? Or activation?
    # Let's say activation (passive use)
    if context == "activation":
        game.board.remove_infection(1)
        game.log("Mucous Membrane removed 1 token.")

# --- Cytokine Effects ---

def effect_il_12(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If a DC or CD8 T cell is on the board, gain +1 Cytokine."
    bonus = 1 if has_deployed(game, "Dendritic") or has_deployed(game, "Cytotoxic") else 0
    game.current_player.gain_cytokine(1 + bonus)
    game.log(f"IL-12: Gained {1+bonus} Cytokines.")

def effect_ifn_ab(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If a DC is on board, gain +1 Cytokine; CD8 gets +1 antiviral this turn."
    bonus = 1 if has_deployed(game, "Dendritic") else 0
    game.current_player.gain_cytokine(1 + bonus)
    if has_deployed(game, "Cytotoxic"):
        game.board.active_buffs["CD8_Boost"] = 1
    game.log(f"IFN-a/b: Gained {1+bonus} Cytokines.")

def effect_tnf_a(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If M1 macrophage is present, all innate cells gain +1 attack this turn."
    game.current_player.gain_cytokine(1)
    if game.board.active_buffs.get("M1_Mode"):
        game.board.active_buffs["Innate_Boost"] = 1
        game.log("TNF-a: Innate cells boosted.")

def effect_il_1b(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If Neutrophil or M1 Macrophage is on the board, summon 1 free Neutrophil."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "Neutrophil") or game.board.active_buffs.get("M1_Mode"):
        # Summon Neutrophil
        # Create new card instance
        from .models import ImmuneCard
        new_card = ImmuneCard("Summoned Neutrophil", "Immune", "Summoned", 0, 2, 0, sub_type="Neutrophil")
        game.current_player.deployed_cards.append(new_card)
        game.log("IL-1β: Summoned 1 Neutrophil.")

def effect_il_10(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If M2 macrophage present, reduce Pathogen damage by 1 this round."
    game.current_player.gain_cytokine(1)
    # M2 mode?
    if game.board.active_buffs.get("M2_Mode"):
        game.board.active_buffs["Damage_Reduction"] = 1
        game.log("IL-10: Damage reduction active.")

def effect_ifn_gamma(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If NK or ILC1 is on board, Macrophages switch to M1 mode."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "Natural Killer") or has_deployed(game, "ILC1"):
        game.board.active_buffs["M1_Mode"] = True
        game.log("IFN-γ: Macrophages switched to M1 Mode.")

def effect_il_4(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If Mast Cell present, B cells enter IgE mode..."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "Mast Cell"):
        game.board.active_buffs["IgE_Mode"] = True
        game.log("IL-4: B Cells entered IgE Mode.")

def effect_il_5(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If ILC2 or Eosinophils present, deal double parasite damage this turn."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "ILC2") or has_deployed(game, "Eosinophil"):
        game.board.active_buffs["Double_Parasite_Damage"] = True
        game.log("IL-5: Double Parasite Damage active.")

def effect_il_17(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If Neutrophils or ILC3 present, recruit 2 Neutrophils instead of 1."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "Neutrophil") or has_deployed(game, "ILC3"):
        # Summon 2 Neutrophils
        from .models import ImmuneCard
        for _ in range(2):
            new_card = ImmuneCard("Summoned Neutrophil", "Immune", "Summoned", 0, 2, 0, sub_type="Neutrophil")
            game.current_player.deployed_cards.append(new_card)
        game.log("IL-17: Recruited 2 Neutrophils.")

def effect_il_6(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    # "Gain 1 Cytokine. If Plasma Cell present, produce 2 antibodies this turn."
    game.current_player.gain_cytokine(1)
    if has_deployed(game, "Plasma Cell"):
        # Produce antibodies -> Remove tokens?
        game.board.remove_infection(10) # 2 antibodies = 10 tokens?
        game.log("IL-6: Plasma Cell produced massive antibodies.")

# --- ILC Effects ---
def effect_ilc1(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        game.current_player.gain_cytokine(1)
        game.board.active_buffs["M1_Mode"] = True
        game.log("ILC1: Macrophages -> M1 Mode.")

def effect_ilc2(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        game.current_player.gain_cytokine(1)
        game.board.active_buffs["Eosinophil_Boost"] = 1
        game.log("ILC2: Eosinophils boosted.")

def effect_ilc3(game: 'Game', card: 'ImmuneCard', context: str, **kwargs):
    if context == "activation":
        game.current_player.gain_cytokine(1)
        from .models import ImmuneCard
        new_card = ImmuneCard("Summoned Neutrophil", "Immune", "Summoned", 0, 2, 0, sub_type="Neutrophil")
        game.current_player.deployed_cards.append(new_card)
        game.log("ILC3: Spawned Neutrophil.")

# --- Pathogen Effects ---

def effect_pathogen_acute_inflammation(game: 'Game', card: 'PathogenCard', context: str, **kwargs):
    # "Place Infection tokens equal to the current Infectivity. Immediatly deal damage to the body."
    tokens = max(0, game.board.infectivity)
    game.board.add_infection(tokens)
    damage = game.board.gravity # Or some other calc?
    game.board.take_damage(1, damage) # Deal immediate damage?
    game.log(f"Acute Inflammation: Added {tokens} tokens and dealt immediate damage.")

def effect_pathogen_latent_phase(game: 'Game', card: 'PathogenCard', context: str, **kwargs):
    # "Infection does not occur this turn"
    game.board.flags["Prevent_Spread"] = True
    game.log("Latent Phase: Infection spread prevented this turn.")

# --- Registry ---

EFFECT_REGISTRY: Dict[str, Callable] = {
    "Chemokine Signaling": effect_chemokine_signaling,
    "Novice B Cell": effect_novice_b_cell,
    "Cytokine Network": effect_cytokine_network,
    "Rapid Response Neutrophil": effect_rapid_response_neutrophil,
    "Antibody Coating": effect_antibody_coating,
    "Dendritic Cell": effect_dendritic_cell,
    "Natural Killer Cell": effect_natural_killer,
    "Interferon Burst": effect_interferon_burst,
    "Helper T Cell": effect_helper_t_cell,
    "Cytotoxic T Cell": effect_cytotoxic_t_cell,
    "Regulatory T Cell": effect_regulatory_t_cell,
    "Mucous Membrane": effect_mucous_membrane,
    "Basic Macrophage": effect_dendritic_cell, # Same APC logic
    
    # Cytokines
    "IL-12": effect_il_12,
    "IFN-a/b": effect_ifn_ab,
    "TNF-a": effect_tnf_a,
    "IL-1β": effect_il_1b,
    "IL-10": effect_il_10,
    "IFN-γ": effect_ifn_gamma,
    "IL-4": effect_il_4,
    "IL-5": effect_il_5,
    "IL-17": effect_il_17,
    "IL-6": effect_il_6,
    
    # ILCs
    "ILC1": effect_ilc1,
    "ILC2": effect_ilc2,
    "ILC3": effect_ilc3,
    
    # Pathogens
    "Acute Inflammation": effect_pathogen_acute_inflammation,
    "Latent Phase": effect_pathogen_latent_phase,
}

def trigger_effect(game: 'Game', card: Any, context: str = "activation", **kwargs):
    """
    Trigger a card's effect.
    """
    # Check registry
    if card.name in EFFECT_REGISTRY:
        EFFECT_REGISTRY[card.name](game, card, context, **kwargs)
        return True
    
    # Fallback for Cytokines (if not in registry but is cytokine)
    if hasattr(card, 'card_type') and card.card_type == "Cytokine":
        # Default: Gain 1
        game.current_player.gain_cytokine(1)
        game.log(f"{card.name}: Gained 1 Cytokine (Default).")
        return True
        
    return False
