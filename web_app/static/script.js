const API_URL = ""; // Relative path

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
    // Stats
    document.getElementById('turn').textContent = state.board.turn;
    document.getElementById('infection').textContent = state.board.total_infection;
    document.getElementById('infectivity').textContent = state.board.infectivity;
    document.getElementById('gravity').textContent = state.board.gravity;
    document.getElementById('damage').textContent = state.board.damage;
    document.getElementById('max-damage').textContent = state.board.max_damage;
    document.getElementById('cytokines').textContent = state.player.cytokines;
    document.getElementById('actions').textContent = state.player.actions_remaining;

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

    // Shop
    const shopContainer = document.getElementById('shop-cards');
    shopContainer.innerHTML = '';
    state.shop.forEach((card, index) => {
        shopContainer.appendChild(createCardElement(card, index, 'shop'));
    });

    // Hand
    const handContainer = document.getElementById('hand-cards');
    handContainer.innerHTML = '';
    state.player.hand.forEach((card, index) => {
        handContainer.appendChild(createCardElement(card, index, 'hand'));
    });

    // Deployed
    const deployedContainer = document.getElementById('deployed-cards');
    deployedContainer.innerHTML = '';
    state.player.deployed_cards.forEach((card, index) => {
        deployedContainer.appendChild(createCardElement(card, index, 'deployed'));
    });

    // Logs
    const logsContainer = document.getElementById('logs-content');
    logsContainer.innerHTML = '';
    // Reverse logs to show newest first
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

function createCardElement(card, index, location) {
    const el = document.createElement('div');
    el.className = `card ${card.is_tapped ? 'exhausted' : ''}`;
    
    let actionsHtml = '';
    if (location === 'shop') {
        actionsHtml = `<button class="card-btn btn-buy" onclick="buyCard(${index})">Buy (${card.cost})</button>`;
    } else if (location === 'hand') {
        actionsHtml = `<button class="card-btn btn-deploy" onclick="deployCard(${index})">Deploy</button>`;
    } else if (location === 'deployed') {
        if (!card.is_tapped) {
            actionsHtml = `
                <button class="card-btn btn-activate" onclick="activateCard(${index})">Act</button>
                <button class="card-btn btn-attack" onclick="attackCard(${index})">Atk</button>
            `;
        } else {
            actionsHtml = `<span style="font-size:0.7rem; color:#94a3b8; text-align:center; width:100%;">Exhausted</span>`;
        }
    } else if (location === 'target') {
        // No buttons for target selection, just the card itself is clickable (handled by parent)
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

// Actions
window.buyCard = (index) => postAction('buy', { index });
window.deployCard = (index) => postAction('deploy', { index });

// Target Selection Logic
let pendingActivationIndex = null;

window.activateCard = (index) => {
    // Check if card needs target. For now, assume Support/Special might.
    // Ideally, we check card data. But we only have index.
    // We can fetch state to get card, or pass card data?
    // Let's just ALWAYS show the modal for now if there are other deployed cards.
    // Or better: fetch state, check card type.
    // Since we have state in render, we can't easily access it here without storing it globally.
    // Let's store last state globally.
    
    const card = window.lastState.player.deployed_cards[index];
    if (!card) return;

    // Cards that typically need targets:
    const needsTarget = ["Helper T Cell", "Dendritic Cell"].some(name => card.name.includes(name));
    
    if (needsTarget) {
        pendingActivationIndex = index;
        showTargetModal();
    } else {
        postAction('activate', { index });
    }
};

function showTargetModal() {
    const modal = document.getElementById('target-modal');
    const list = document.getElementById('target-list');
    list.innerHTML = '';
    
    window.lastState.player.deployed_cards.forEach((card, idx) => {
        // Don't target self? Or maybe yes?
        if (idx === pendingActivationIndex) return; 
        
        const el = createCardElement(card, idx, 'target');
        el.onclick = () => confirmTarget(idx);
        list.appendChild(el);
    });
    
    modal.classList.remove('hidden');
}

window.cancelTarget = () => {
    document.getElementById('target-modal').classList.add('hidden');
    pendingActivationIndex = null;
};

window.confirmTarget = (targetIndex) => {
    document.getElementById('target-modal').classList.add('hidden');
    postAction('activate', { 
        index: pendingActivationIndex, 
        target_index: targetIndex 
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

// Initial Load
window.lastState = null;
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
setInterval(fetchState, 2000); // Poll every 2s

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
