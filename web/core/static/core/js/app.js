
document.addEventListener("DOMContentLoaded", () => {
    const tabBar = document.getElementById("tab-bar");
    const tabContent = document.getElementById("tab-content");
    const tree = document.getElementById("navigation-tree");
    const searchInput = document.getElementById("search-input");

    const tabs = new Map([
        ["info", {
            title: "Info",
            content: `
                <div class="welcome">
                    <h1>Growbies</h1>
                    <p>Welcome to the Growbies workspace.</p>
                    <p class="muted">
                        Select an item from the navigation pane to get started.
                    </p>
                </div>`
        }]
    ]);

    let activeTab = "info";
    let ascending = true;

    function activateTab(id) {
        if (!tabs.has(id)) return;

        activeTab = id;

        tabBar.querySelectorAll(".tab").forEach(tab => {
            const active = tab.dataset.tab === id;
            tab.classList.toggle("active", active);
            tab.setAttribute("aria-selected", String(active));
        });

        tabContent.innerHTML = tabs.get(id).content;
    }

    function openTab(id, title) {
        if (!tabs.has(id)) {
            tabs.set(id, {
                title,
                content: `
                    <div class="welcome">
                        <h1>${escapeHTML(title)}</h1>
                        <p class="muted">Workspace for ${escapeHTML(title)}.</p>
                    </div>`
            });

            const tab = document.createElement("button");
            tab.className = "tab";
            tab.dataset.tab = id;
            tab.setAttribute("role", "tab");
            tab.setAttribute("aria-selected", "false");

            const label = document.createElement("span");
            label.textContent = title;
            tab.appendChild(label);

            const close = document.createElement("span");
            close.className = "tab-close";
            close.textContent = "×";
            close.setAttribute("role", "button");
            close.setAttribute("aria-label", `Close ${title} tab`);

            tab.appendChild(close);
            tabBar.appendChild(tab);
        }

        activateTab(id);
    }

    function closeTab(id) {
        if (id === "info" || !tabs.has(id)) return;

        tabs.delete(id);

        tabBar.querySelector(`[data-tab="${CSS.escape(id)}"]`)?.remove();

        if (activeTab === id) {
            activateTab("info");
        }
    }

    function escapeHTML(value) {
        return value.replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    // Navigation tree selection and expansion

    tree.addEventListener("click", event => {
        const node = event.target.closest(".tree-node");
        if (!node) return;

        if (node.hasAttribute("aria-expanded")) {
            const expanded = node.getAttribute("aria-expanded") === "true";
            node.setAttribute("aria-expanded", String(!expanded));

            const arrow = node.querySelector(".tree-arrow");
            if (arrow) arrow.textContent = expanded ? "▸" : "▾";

            return;
        }

        if (node.dataset.item) {
            tree.querySelectorAll(".tree-node.selected")
                .forEach(item => item.classList.remove("selected"));

            node.classList.add("selected");

            const title = node.dataset.item;
            const id = `device-${title.toLowerCase().replace(/\s+/g, "-")}`;

            openTab(id, title);
        }
    });

    // Workspace tab selection and closing

    tabBar.addEventListener("click", event => {
        const tab = event.target.closest(".tab");
        if (!tab) return;

        const id = tab.dataset.tab;

        if (event.target.closest(".tab-close")) {
            closeTab(id);
            return;
        }

        activateTab(id);
    });

    // Search navigation tree

    searchInput.addEventListener("input", () => {
        const query = searchInput.value.toLowerCase().trim();

        tree.querySelectorAll(".tree-node").forEach(node => {
            const matches = node.textContent.toLowerCase().includes(query);
            node.hidden = !matches;
        });
    });

    // Refresh resets the navigation search

    document.getElementById("refresh-button").addEventListener("click", () => {
        searchInput.value = "";
        tree.querySelectorAll(".tree-node").forEach(node => {
            node.hidden = false;
        });
    });

    // Filter focuses the search field

    document.getElementById("filter-button").addEventListener("click", () => {
        searchInput.focus();
    });

    // Sort device entries alphabetically

    document.getElementById("sort-button").addEventListener("click", () => {
        ascending = !ascending;

        tree.querySelectorAll(".tree-children").forEach(group => {
            const devices = Array.from(group.children)
                .filter(node => node.classList.contains("device-node"));

            devices.sort((a, b) => {
                const result = a.dataset.item.localeCompare(b.dataset.item);
                return ascending ? result : -result;
            });

            devices.forEach((device, index) => {
                const branch = device.querySelector(".tree-branch");
                if (branch) {
                    branch.textContent =
                        index === devices.length - 1 ? "└──" : "├──";
                }
                group.appendChild(device);
            });
        });
    });

    // Application menu

    const menu = document.getElementById("application-menu");

    document.getElementById("menu-button").addEventListener("click", () => {
        menu.hidden = !menu.hidden;
    });

    document.addEventListener("click", event => {
        if (!event.target.closest("#application-menu") &&
            !event.target.closest("#menu-button")) {
            menu.hidden = true;
        }
    });

    // Initial state

    activateTab("info");
});
