for (const editor of document.querySelectorAll(".invite-editor")) {
    const rows = editor.querySelector(".invite-rows");
    editor.querySelector(".add-email").onclick = () => {
        const row = rows.firstElementChild.cloneNode(true);
        const input = row.querySelector("input");
        input.removeAttribute("id");
        row.querySelectorAll("input").forEach(field => field.value = "");
        rows.append(row);
        input.focus();
    };
    rows.onclick = event => {
        if (!event.target.closest(".remove-email")) return;
        const row = event.target.closest(".invite-row");
        if (rows.children.length > 1) row.remove();
        else row.querySelectorAll("input").forEach(field => field.value = "");
        rows.querySelector("input").focus();
    };
}
