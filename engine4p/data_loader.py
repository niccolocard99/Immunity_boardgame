import csv
import os
from typing import List, Tuple
from .models import ImmuneCard, PathogenCard, BCell, TCell, Cytokine, APC, Neutrophil, ILC, Terrain, SpecialCard, SupportCard

def load_immune_cards(file_path: str) -> Tuple[List[ImmuneCard], List[ImmuneCard]]:
    immune_cards = []
    cytokine_cards = []
    if not os.path.exists(file_path):
        print(f"Warning: File not found: {file_path}")
        return immune_cards, cytokine_cards

    with open(file_path, 'r', encoding='utf-8') as f:
        # Read lines until we find the header
        lines = f.readlines()
        start_line = 0
        for i, line in enumerate(lines):
            if "Card Name" in line:
                start_line = i
                break
        
        # Manually parse header to strip whitespace
        header_line = lines[start_line]
        fieldnames = [h.strip() for h in header_line.split(',')]
        
        # Create reader with cleaned fieldnames, skipping the header line in data
        reader = csv.DictReader(lines[start_line+1:], fieldnames=fieldnames)
        
        for row in reader:
            # Skip empty rows or rows without a card name
            if not row.get('Card Name'):
                continue
                
            name = row['Card Name'].strip()
            card_type = row.get('Type', 'Unknown').strip()
            effect = row.get('Effect', '').strip()
            
            # Parse numeric fields with defaults
            try:
                attack = int(float(row.get('Attack', 0) or 0))
            except ValueError:
                attack = 0
                
            try:
                copies = int(float(row.get('Copies', 0) or 0))
            except ValueError:
                copies = 0
            
            cost = 1
            
            # Read Script column if it exists
            script = row.get('Script', '').strip()
            
            # Create Card objects based on copies
            for _ in range(copies):
                # Determine class based on Type
                # Mapping:
                # B Cell -> BCell
                # T Cell -> TCell
                # Cytokine -> Cytokine
                # Macrophage -> APC
                # Neutrophil -> Neutrophil
                # ILC -> ILC
                # Terrain -> Terrain
                # Special -> SpecialCard (unless Dendritic Cell -> APC)
                # Support -> SupportCard
                
                cls = ImmuneCard
                if card_type == "B Cell":
                    cls = BCell
                elif card_type == "T Cell":
                    cls = TCell
                elif card_type == "Cytokine":
                    cls = Cytokine
                elif card_type == "Macrophage":
                    cls = APC
                elif card_type == "Neutrophil":
                    cls = Neutrophil
                elif card_type == "ILC":
                    cls = ILC
                elif card_type == "Terrain":
                    cls = Terrain
                elif card_type == "Special":
                    if "Dendritic" in name:
                        cls = APC
                    else:
                        cls = SpecialCard
                elif card_type == "Support":
                    if "Dendritic" in name:
                        cls = APC
                    else:
                        cls = SupportCard
                
                card = cls(
                    name=name,
                    card_type="Immune" if card_type != "Cytokine" else "Cytokine",
                    effect_text=effect,
                    cost=cost,
                    attack=attack,
                    copies=copies,
                    sub_type=card_type,
                    script=script
                )
                if isinstance(card, Cytokine):
                    cytokine_cards.append(card)
                else:
                    immune_cards.append(card)
                
    return immune_cards, cytokine_cards

def load_pathogen_cards(file_path: str) -> List[PathogenCard]:
    cards = []
    if not os.path.exists(file_path):
        print(f"Warning: File not found: {file_path}")
        return cards

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        start_line = 0
        for i, line in enumerate(lines):
            if "Card Name" in line:
                start_line = i
                break
                
        # Manually parse header to strip whitespace
        header_line = lines[start_line]
        fieldnames = [h.strip() for h in header_line.split(',')]
        
        # Create reader with cleaned fieldnames
        reader = csv.DictReader(lines[start_line+1:], fieldnames=fieldnames)
        
        for row in reader:
            if not row.get('Card Name'):
                continue
                
            name = row['Card Name'].strip()
            card_type = "Pathogen"
            effect = row.get('Effect', '').strip()
            simulation_effect = row.get('effect_for_simulation', '').strip()
            pathogen_type = row.get('Pathogen_type', 'Unknown').strip()
            
            # Parse modifiers
            try:
                infectivity = int(float(row.get('Infectivity', 0) or 0))
            except ValueError:
                infectivity = 0
                
            try:
                gravity = int(float(row.get('Gravity', 0) or 0))
            except ValueError:
                gravity = 0
            
            card = PathogenCard(
                name=name,
                card_type=card_type,
                effect_text=effect,
                infectivity_mod=infectivity,
                gravity_mod=gravity,
                simulation_effect=simulation_effect,
                pathogen_type=pathogen_type
            )
            cards.append(card)
            
    return cards
