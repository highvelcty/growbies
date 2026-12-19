
export class Notebook {
    constructor(node) {
        this.node = node;
        this.tabs = new Map();
        this.activeTab = "info";

        this.element = document.createElement("div");
        this.element.className = "notebook";
        this.element.hidden = true;

        this.tabBar = document.createElement("header");
        this.tabBar.className = "notebook-tab-bar";
        this.tabBar.setAttribute("role", "tablist");

        this.tabContent = document.createElement("section");
        this.tabContent.className = "notebook-content";

        this.element.append(this.tabBar, this.tabContent);

        this.addTab("info", "Info", `
            <div class="welcome">
                <h1>${this.escapeHTML(node.name)}</h1>
                <p class="muted">
                    Information about this ${this.escapeHTML(node.type)}.
                </p>
            </div>
        `, false);

        this.activateTab("info");
    }

    addTab(id, title, content, closable = true) {
        if (this.tabs.has(id)) return;

        const tab = document.createElement("button");
        tab.className = "tab";
        tab.dataset.tab = id;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-selected", "false");

        const label = document.createElement("span");
        label.textContent = title;
        tab.appendChild(label);

        if (closable) {
            const close = document.createElement("span");
            close.className = "tab-close";
            close.textContent = "×";
            close.setAttribute("aria-label", `Close ${title} tab`);
            tab.appendChild(close);
        }

        this.tabBar.appendChild(tab);

        const panel = document.createElement("div");
        panel.className = "tab-panel";
        panel.innerHTML = content;
        panel.hidden = true;
        this.tabContent.appendChild(panel);

        this.tabs.set(id, { title, tab, panel, closable });
    }

    activateTab(id) {
        if (!this.tabs.has(id)) return;

        this.activeTab = id;

        for (const [tabId, item] of this.tabs) {
            const active = tabId === id;
            item.tab.classList.toggle("active", active);
            item.tab.setAttribute("aria-selected", String(active));
            item.panel.hidden = !active;
        }
    }

    closeTab(id) {
        const item = this.tabs.get(id);

        if (!item || !item.closable) return;

        item.tab.remove();
        item.panel.remove();
        this.tabs.delete(id);

        if (this.activeTab === id) {
            this.activateTab("info");
        }
    }

    escapeHTML(value) {
        return String(value).replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }
}
