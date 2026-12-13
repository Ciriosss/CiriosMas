const copyButton = document.getElementById("copy-event-link");
const linkField = document.getElementById("share-url");
const feedback = document.getElementById("copy-status");

copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(linkField.value);
        feedback.textContent = "Link copied.";
    } catch {
        linkField.focus();
        linkField.select();
        feedback.textContent = "Link selected. Use your device's Copy command.";
    }
});
