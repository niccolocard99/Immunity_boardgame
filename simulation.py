import pandas as pd
import random
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter

def load_and_prepare_deck(csv_path):
    """Loads cards, filters out Cytokines, and builds the deck based on copies."""
    df = pd.read_csv(csv_path)
    
    # Filter out Cytokines
    # Note: The CSV might have whitespace, so we strip strings
    df['Type'] = df['Type'].astype(str).str.strip()
    df = df[df['Type'] != 'Cytokine']
    
    # Also ensure we only take cards with Copies > 0
    # Handle potential non-numeric 'Copies' if any (though CSV looked cleanish, safety first)
    df['Copies'] = pd.to_numeric(df['Copies'], errors='coerce').fillna(0).astype(int)
    df = df[df['Copies'] > 0]

    # Filter out rows with missing Card Name
    df = df.dropna(subset=['Card Name'])
    
    deck = []
    for _, row in df.iterrows():
        count = row['Copies']
        card_name = row['Card Name']
        card_type = row['Type']
        # We store a tuple or object. Let's store a dict for easy access
        for _ in range(count):
            deck.append({'name': card_name, 'type': card_type})
            
    return deck, df

def simulate_draws(deck, hand_size, num_simulations=10000):
    """Simulates drawing 'hand_size' cards from the deck 'num_simulations' times."""
    
    all_draws = []
    type_counts_per_turn = []
    
    for _ in range(num_simulations):
        # Shuffle and draw
        current_deck = deck.copy()
        random.shuffle(current_deck)
        hand = current_deck[:hand_size]
        
        all_draws.extend(hand)
        
        # Count types in this hand
        types = [card['type'] for card in hand]
        type_counts_per_turn.append(Counter(types))
        
    return all_draws, type_counts_per_turn

def analyze_and_plot(deck, all_draws, type_counts_per_turn, hand_size, suffix=""):
    """Analyzes results and generates plots."""
    
    total_draws = len(all_draws)
    draw_counts = Counter([card['name'] for card in all_draws])
    type_counts = Counter([card['type'] for card in all_draws])
    
    # --- Analysis 1: Individual Card Probabilities ---
    card_stats = pd.DataFrame.from_dict(draw_counts, orient='index', columns=['count'])
    card_stats['freq_percent'] = (card_stats['count'] / total_draws) * 100
    card_stats = card_stats.sort_values('freq_percent', ascending=False)
    
    print(f"\n--- Analysis for {hand_size} cards per turn ---")
    print("Top 10 most drawn CARDS:")
    print(card_stats.head(10))
    
    # Plot 1: Card Draw Frequency (Top 20)
    plt.figure(figsize=(12, 8))
    sns.barplot(x=card_stats.head(20)['freq_percent'], y=card_stats.head(20).index, palette='viridis')
    plt.title(f'Top 20 Card Draw Frequencies ({hand_size} cards/turn)')
    plt.xlabel('Frequency (% of total cards drawn)')
    plt.tight_layout()
    plt.savefig(f'card_frequencies_{suffix}.png')
    plt.close()
    
    # --- Analysis 2: Card Type Distribution (Overall) ---
    type_stats = pd.DataFrame.from_dict(type_counts, orient='index', columns=['count'])
    type_stats['freq_percent'] = (type_stats['count'] / total_draws) * 100
    type_stats = type_stats.sort_values('freq_percent', ascending=False)
    
    print("\nTop most drawn TYPES:")
    print(type_stats)
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x=type_stats['freq_percent'], y=type_stats.index, palette='magma')
    plt.title(f'Overall Card Type Distribution ({hand_size} cards/turn)')
    plt.xlabel('Frequency (% of total cards drawn)')
    plt.tight_layout()
    plt.savefig(f'type_distribution_{suffix}.png')
    plt.close()
    
    # --- Analysis 3: Distribution of Types per Turn (Per Hand) ---
    interesting_types = ['B Cell', 'T Cell', 'Macrophage', 'Neutrophil', 'Special', 'Terrain']
    
    data_for_hist = []
    for counts in type_counts_per_turn:
        # Ensure we have 0s for missing types
        row = {t: counts.get(t, 0) for t in interesting_types}
        data_for_hist.append(row)
    
    df_hist = pd.DataFrame(data_for_hist)
    
    # Calculate "Probability of drawing at least 1" for each type
    print("\nProbability of drawing at least ONE of each type per turn:")
    for t in interesting_types:
        prob = (df_hist[t] > 0).mean() * 100
        print(f"{t}: {prob:.1f}%")

    # Melt for plotting
    df_melted = df_hist.melt(var_name='Card Type', value_name='Count per Hand')
    
    # Use a FacetGrid (catplot) to show separate histograms for each type
    # This avoids the confusion of overlapping bars or stacked bars
    g = sns.catplot(
        data=df_melted, 
        x='Count per Hand', 
        col='Card Type', 
        col_wrap=3, 
        kind='count', 
        height=3, 
        aspect=1.5,
        sharey=False # Let Y axis vary so we can see rare types better
    )
    g.fig.suptitle(f'Distribution of Card Counts per Hand ({hand_size} cards/turn)', y=1.02)
    g.set_axis_labels("Count in Hand", "Number of Turns")
    
    # Add percentage labels on top of bars
    for ax in g.axes.flat:
        total_turns = len(type_counts_per_turn)
        for p in ax.patches:
            height = p.get_height()
            if height > 0:
                ax.text(p.get_x() + p.get_width()/2., height + 5,
                        f'{height/total_turns*100:.1f}%',
                        ha="center", fontsize=9)

    plt.savefig(f'types_per_hand_{suffix}.png')
    plt.close()

def main():
    csv_path = 'cards.csv'
    try:
        deck, df = load_and_prepare_deck(csv_path)
    except FileNotFoundError:
        print(f"Error: {csv_path} not found.")
        return

    print(f"Deck loaded. Total cards in deck: {len(deck)}")
    
    # Simulation 1: 3 cards
    print("Simulating 3 cards per turn...")
    draws_3, counts_3 = simulate_draws(deck, hand_size=3)
    analyze_and_plot(deck, draws_3, counts_3, hand_size=3, suffix="3_cards")
    
    # Simulation 2: 4 cards
    print("Simulating 4 cards per turn...")
    draws_4, counts_4 = simulate_draws(deck, hand_size=4)
    analyze_and_plot(deck, draws_4, counts_4, hand_size=4, suffix="4_cards")
    
    print("\nDone. Plots saved.")

if __name__ == "__main__":
    main()
