from engine.data_loader import load_immune_cards

file_path = "Immunity_immune_cards_V2.csv"
immune_cards, cytokine_cards = load_immune_cards(file_path)

print(f"Loaded {len(immune_cards)} immune cards.")
print(f"Loaded {len(cytokine_cards)} cytokine cards.")

print("\nSample Immune Cards Types:")
for card in immune_cards[:5]:
    print(f"'{card.name}': Type='{card.sub_type}'")

# Check if any cards have "Cytokine" in their type but ended up in immune_cards
print("\nChecking for misclassified Cytokine cards in Immune Deck:")
for card in immune_cards:
    if "Cytokine" in card.sub_type:
        print(f"Found '{card.name}' with type '{card.sub_type}' in Immune Deck!")
