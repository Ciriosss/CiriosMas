const ledger = document.querySelector(".cash-ledger");
const formatChips = new Intl.NumberFormat("en-GB");

function readCount(row, field) {
    const input = row.querySelector('input[name^="' + field + '_"]');
    const value = input ? input.value : row.dataset[field];
    if (input?.validity.badInput || (value && !/^\d+$/.test(value))) return null;
    return BigInt(value || 0);
}

function updateTotals() {
    let buyins = 0n;
    let entered = 0n;
    let validBuyins = true;
    let validChips = true;
    for (const row of ledger.tBodies[0].rows) {
        const count = readCount(row, "buyins");
        const chips = readCount(row, "chips");
        if (count === null) validBuyins = false;
        else buyins += count;
        if (chips === null) validChips = false;
        else entered += chips;
    }
    const issued = buyins * BigInt(ledger.dataset.chipValue);
    const remaining = issued - entered;
    ledger.querySelector("[data-total-buyins]").textContent = validBuyins ? formatChips.format(buyins) : "—";
    ledger.querySelector("[data-issued]").textContent = validBuyins ? formatChips.format(issued) : "—";
    const difference = ledger.querySelector(".chip-difference");
    difference.classList.toggle("balanced", validBuyins && validChips && remaining === 0n);
    if (!validBuyins || !validChips) difference.textContent = "Enter whole, non-negative counts.";
    else if (remaining < 0n) difference.textContent = formatChips.format(-remaining) + " chips over total";
    else difference.textContent = formatChips.format(remaining) + " chips remaining" + (remaining === 0n ? " · Balanced" : "");
}

ledger.addEventListener("input", updateTotals);
updateTotals();
