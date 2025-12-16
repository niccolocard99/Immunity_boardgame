const API_URL = ""; // Relative path

// State tracking
window.lastState = null;
window.viewedPlayerIndex = 0; // Which player's cards we're currently viewing

async function fetchState() {
    try {
        const response = await fetch(`${API_URL}/state`);
        const state = await response.json();
        window.lastState = state;
        render(state);
    } catch (error) {
        console.error("Error fetching state:", error);
    }
}

async function postAction(action, data = {}) {
    try {
        const response = await fetch(`${API_URL}/action/${action}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (response.ok) {
            fetchState();
        } else {
            console.error("Action failed:", await response.text());
        }
    } catch (error) {
        console.error("Error sending action:", error);
    }
}

function render(state) {
    // Board Stats
    document.getElementById('turn').textContent = state.board.turn;
    document.getElementById('infection').textContent = state.board.total_infection;
    document.getElementById('infectivity').textContent = state.board.infectivity;
    document.getElementById('gravity').textContent = state.board.gravity;
    document.getElementById('damage').textContent = state.board.damage;
    document.getElementById('max-damage').textContent = state.board.max_damage;

    // Current Player indicator
    document.getElementById('current-player-name').textContent = state.current_player_name;

    // Update visuals
    updateVisualBar('infectivity-visual', state.board.infectivity, 'infectivity');
    updateVisualBar('gravity-visual', state.board.gravity, 'gravity');

    // Infection Piles
    const pilesContainer = document.getElementById('infection-piles');
    pilesContainer.innerHTML = '';
    for (const [color, count] of Object.entries(state.board.infection_tokens)) {
        const pile = document.createElement('div');
        pile.className = `pile ${color}`;
        pile.textContent = count;
        pilesContainer.appendChild(pile);
    }

    // Player Tabs
    updatePlayerTabs(state);

    // Render viewed player's board
    renderPlayerBoard(state, window.viewedPlayerIndex);

    // Shop
    const shopContainer = document.getElementById('shop-cards');
    shopContainer.innerHTML = '';
    state.shop.forEach((card, index) => {
        shopContainer.appendChild(createCardElement(card, index, 'shop', state));
    });

    // Logs
    const logsContainer = document.getElementById('logs-content');
    logsContainer.innerHTML = '';
    [...state.logs].reverse().forEach(log => {
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        entry.textContent = log;
        logsContainer.appendChild(entry);
    });

    // Game Over
    if (state.game_over) {
        const modal = document.getElementById('game-over-modal');
        const title = document.getElementById('game-over-title');
        const msg = document.getElementById('game-over-message');
        
        modal.classList.remove('hidden');
        if (state.win) {
            title.textContent = "VICTORY";
            title.style.color = "var(--success-color)";
            msg.textContent = "The immune system has successfully defended the body!";
        } else {
            title.textContent = "GAME OVER";
            title.style.color = "var(--danger-color)";
            msg.textContent = "The infection has overwhelmed the body.";
        }
    } else {
        document.getElementById('game-over-modal').classList.add('hidden');
    }
}

function updatePlayerTabs(state) {
    const tabs = document.querySelectorAll('.player-tab');
    tabs.forEach((tab, idx) => {
        const player = state.players[idx];
        const isActive = idx === window.viewedPlayerIndex;
        const isCurrent = idx === state.current_player_index;
        
        tab.classList.toggle('active', isActive);
        tab.classList.toggle('current-turn', isCurrent);
        
        // Update mini stats
        const statsSpan = tab.querySelector('.player-stats-mini');
        if (statsSpan && player) {
            statsSpan.textContent = `(${player.cytokines}¢ | ${player.hand.length}h | ${player.deployed_cards.length}d)`;
        }
    });
}

function renderPlayerBoard(state, playerIndex) {
    const player = state.players[playerIndex];
    if (!player) return;

    const isCurrentPlayer = playerIndex === state.current_player_index;
    const viewedName = player.name;

    // Update header labels
    document.getElementById('viewed-player-name').textContent = viewedName;
    document.getElementById('viewed-player-name-hand').textContent = viewedName;
    document.getElementById('player-cytokines').textContent = player.cytokines;
    document.getElementById('player-actions').textContent = player.actions_remaining;

    // Hand
    const handContainer = document.getElementById('hand-cards');
    handContainer.innerHTML = '';
    player.hand.forEach((card, index) => {
        const location = isCurrentPlayer ? 'hand' : 'hand-readonly';
        handContainer.appendChild(createCardElement(card, index, location, state));
    });

    // Deployed
    const deployedContainer = document.getElementById('deployed-cards');
    deployedContainer.innerHTML = '';
    player.deployed_cards.forEach((card, index) => {
        const location = isCurrentPlayer ? 'deployed' : 'deployed-readonly';
        deployedContainer.appendChild(createCardElement(card, index, location, state));
    });
}

function createCardElement(card, index, location, state) {
    const el = document.createElement('div');
    el.className = `card ${card.is_tapped ? 'exhausted' : ''}`;
    
    let actionsHtml = '';
    if (location === 'shop') {
        actionsHtml = `<button class="card-btn btn-buy" onclick="buyCard(${index})">Buy (${card.cost})</button>`;
    } else if (location === 'hand') {
        actionsHtml = `<button class="card-btn btn-deploy" onclick="deployCard(${index})">Deploy</button>`;
    } else if (location === 'hand-readonly') {
        actionsHtml = `<span style="font-size:0.7rem; color:#64748b;">Not your turn</span>`;
    } else if (location === 'deployed') {
        if (!card.is_tapped) {
            actionsHtml = `
                <button class="card-btn btn-activate" onclick="activateCard(${index})">Act</button>
                <button class="card-btn btn-attack" onclick="attackCard(${index})">Atk</button>
            `;
        } else {
            actionsHtml = `<span style="font-size:0.7rem; color:#94a3b8; text-align:center; width:100%;">Exhausted</span>`;
        }
    } else if (location === 'deployed-readonly') {
        actionsHtml = `<span style="font-size:0.7rem; color:#64748b;">View only</span>`;
    } else if (location === 'target') {
        // No buttons for target selection, card is clickable
    }

    // Antigen Indicators
    let antigenHtml = '';
    if (card.collected_antigens && card.collected_antigens.length > 0) {
        antigenHtml = '<div style="margin-top:4px;">';
        card.collected_antigens.forEach(ag => {
            antigenHtml += `<span class="antigen-indicator ${ag}" title="${ag}"></span>`;
        });
        antigenHtml += '</div>';
    }

    el.innerHTML = `
        <div class="card-title">${card.name}</div>
        <div class="card-type">${card.sub_type || card.card_type}</div>
        <div class="card-text">${card.effect_text}</div>
        <div class="card-stats">
            <span class="card-atk">Atk: ${card.attack}</span>
            ${card.antigen_profile ? `<span>[${card.antigen_profile}]</span>` : ''}
        </div>
        ${antigenHtml}
        <div class="card-actions">
            ${actionsHtml}
        </div>
    `;
    return el;
}

// Player view switching
window.switchPlayerView = (playerIndex) => {
    window.viewedPlayerIndex = playerIndex;
    if (window.lastState) {
        render(window.lastState);
    }
};

// Actions
window.buyCard = (index) => postAction('buy', { index });
window.deployCard = (index) => postAction('deploy', { index });

// Target Selection Logic
let pendingActivationIndex = null;

window.activateCard = (index) => {
    const state = window.lastState;
    if (!state) return;
    
    const currentPlayer = state.players[state.current_player_index];
    const card = currentPlayer.deployed_cards[index];
    if (!card) return;

    // Cards that typically need targets (cross-player training)
    const needsTarget = ["Helper T Cell", "Dendritic Cell", "Macrophage"].some(name => card.name.includes(name));
    
    if (needsTarget) {
        pendingActivationIndex = index;
        showTargetModal(state);
    } else {
        postAction('activate', { index });
    }
};

function showTargetModal(state) {
    const modal = document.getElementById('target-modal');
    const list = document.getElementById('target-list');
    list.innerHTML = '';
    
    // Show ALL deployed cards from ALL players
    state.players.forEach((player, playerIdx) => {
        player.deployed_cards.forEach((card, cardIdx) => {
            // Skip the activating card
            if (playerIdx === state.current_player_index && cardIdx === pendingActivationIndex) return;
            
            const el = createCardElement(card, cardIdx, 'target', state);
            // Add player label
            const label = document.createElement('div');
            label.className = 'target-player-label';
            label.textContent = player.name;
            el.insertBefore(label, el.firstChild);
            
            el.onclick = () => confirmTarget(cardIdx, playerIdx);
            list.appendChild(el);
        });
    });
    
    modal.classList.remove('hidden');
}

window.cancelTarget = () => {
    document.getElementById('target-modal').classList.add('hidden');
    pendingActivationIndex = null;
};

window.confirmTarget = (targetIndex, targetPlayerIndex = null) => {
    document.getElementById('target-modal').classList.add('hidden');
    postAction('activate', { 
        index: pendingActivationIndex, 
        target_index: targetIndex,
        target_player_index: targetPlayerIndex
    });
    pendingActivationIndex = null;
};


window.attackCard = (index) => postAction('attack', { index });
window.passTurn = () => postAction('pass');
window.resetGame = () => {
    fetch(`${API_URL}/reset`, { method: 'POST' }).then(fetchState);
};
window.debugSetup = () => {
    fetch(`${API_URL}/debug/setup`, { method: 'POST' }).then(fetchState);
};

function updateVisualBar(elementId, value, type) {
    const container = document.getElementById(elementId);
    if (!container) return;
    container.innerHTML = '';
    for (let i = 0; i < value; i++) {
        const pip = document.createElement('div');
        pip.className = `visual-pip ${type}`;
        container.appendChild(pip);
    }
}

// Initial Load
fetchState();
setInterval(fetchState, 2000); // Poll every 2s
