const game = document.querySelector(".arcade").dataset.game;
const byId = id => document.getElementById(id);
const pick = byId("pick");
const board = byId("tableau");
const horses = ["Holly", "Comet", "Dasher", "Frost"];
const weights = [4, 3, 2, 1];
const odds = [2.4, 3.2, 4.8, 9.6];
const reels = ["🍒", "🍋", "🔔", "⭐", "7️⃣"];
const random = limit => Math.floor(Math.random() * limit);
let busy = false;
let db;

function option(value, label) {
    pick.add(new Option(label, value));
}
if (game === "slots") {
    pick.hidden = byId("pick-label").hidden = true;
    board.textContent = reels.slice(0, 3).join("　");
    byId("rules").textContent = "One payline, three independent reels. Three matching symbols return 12× your stake. Exactly one pair returns your stake.";
    byId("play").textContent = "Spin the reels";
} else if (game === "horses") {
    horses.forEach((name, i) => {
        option(String(i), name + " · " + odds[i].toFixed(1) + "×");
        const lane = document.createElement("div");
        lane.className = "lane";
        const runner = document.createElement("span");
        runner.className = "runner";
        runner.textContent = "🏇";
        lane.append(runner);
        board.append(lane);
    });
    byId("rules").textContent = "Pick the winner. Lanes run from Holly to Frost, top to bottom. Shorter odds mean a stronger favourite. Returns include the stake, rounded down to whole chips.";
    byId("play").textContent = "Start race";
}

function draw(stake) {
    if (game === "roulette") return roulette.draw();
    if (game === "slots") {
        const symbols = Array.from({length: 3}, () => reels[random(reels.length)]);
        const distinct = new Set(symbols).size;
        return {label: symbols.join("　"), payout: stake * [0,12,1,0][distinct]};
    }
    let ticket = random(10);
    const winner = weights.findIndex(weight => (ticket -= weight) < 0);
    const payout = Number(pick.value) === winner ? Math.floor(stake * Math.round(odds[winner] * 10) / 10) : 0;
    return {winner, label: horses[winner] + " wins", payout};
}

function showBalance(balance) {
    byId("balance").textContent = balance.toLocaleString();
    byId("refill").hidden = balance !== 0;
    byId("play").disabled = busy || balance === 0;
    if (game === "roulette") roulette.setBalance(balance);
}

function wallet(action, stake = 0) {
    const tx = db.transaction("wallet", "readwrite");
    const store = tx.objectStore("wallet");
    const read = store.get("balance");
    let balance, result;
    read.onsuccess = () => {
        balance = read.result ?? 1000;
        if (action === "refill" && balance === 0) balance = 1000;
        if (action === "bet" && stake <= balance) {
            result = draw(stake);
            balance += result.payout - stake;
        }
        store.put(balance, "balance");
    };
    tx.onabort = () => {
        busy = false;
        byId("play").disabled = false;
        byId("outcome").textContent = "Could not save this round. Please try again.";
    };
    tx.oncomplete = () => {
        if (!result) {
            busy = false;
            showBalance(balance);
            if (action === "bet") byId("outcome").textContent = "Choose a stake within your balance.";
            return;
        }
        byId("outcome").textContent = "Round in progress…";
        let timer;
        if (game === "roulette") {
            roulette.spin(result);
        } else if (game === "horses") {
            board.querySelectorAll(".runner").forEach((runner, i) => {
                runner.style.transition = "none";
                runner.style.left = "0";
                runner.getBoundingClientRect();
                runner.style.transition = "";
                runner.style.left = (i === result.winner ? 91 : 45 + random(43)) + "%";
            });
        } else {
            timer = setInterval(() => {
                board.textContent = game === "slots" ? Array.from({length:3}, () => reels[random(5)]).join("　") : random(37);
            }, 85);
        }
        setTimeout(() => {
            clearInterval(timer);
            if (game === "slots") board.textContent = result.label;
            byId("outcome").textContent = result.label + " · Staked " + stake + " chips · Returned " + result.payout + " chips.";
            if (game === "roulette") roulette.finish(result);
            busy = false;
            showBalance(balance);
        }, 1750);
    };
}
const opening = indexedDB.open("ciriosmas-play", 1);
opening.onupgradeneeded = () => opening.result.createObjectStore("wallet");
opening.onsuccess = () => { db = opening.result; wallet("open"); };
opening.onerror = () => { byId("outcome").textContent = "Enable local browser storage to play."; };
byId("wager").onsubmit = event => {
    event.preventDefault();
    const stake = game === "roulette" ? roulette.total() : byId("stake").valueAsNumber;
    if (!db || busy || !Number.isSafeInteger(stake) || stake < 1) return;
    busy = true;
    byId("play").disabled = true;
    wallet("bet", stake);
};
byId("refill").onclick = () => wallet("refill");
