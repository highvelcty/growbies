
import { Node } from "./node.js";
import { NotebookManager } from "./notebook_manager.js";

document.addEventListener("DOMContentLoaded", () => {
    const tree = document.getElementById("navigation-tree");
    const searchInput = document.getElementById("search-input");
    const workspace = document.getElementById("workspace");

    const notebookManager = new NotebookManager(workspace);

    let ascending = true;

    function escapeHTML(value) {
        return String(value).replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    // Mock navigation hierarchy

    const account = new Node({
        id: 1,
        type: "account",
        name: "Account"
    });

    const gateway1 = account.addChild(new Node({
        id: 10,
        type: "gateway",
        name: "Gateway 1"
    }));

    gateway1.addChild(new Node({
        id: 100,
        type: "device",
        name: "Device A"
    }));

    gateway1.addChild(new Node({
        id: 101,
        type: "device",
        name: "Device B"
    }));

    const gateway2 = account.addChild(new Node({
        id: 11,
        type: "gateway",
        name: "Gateway 2"
    }));

    gateway2.addChild(new Node({
        id: 102,
        type: "device",
        name: "Device C"
    }));

    // Associate existing mockup elements with Node instances.

    const nodeByElement = new Map();

    const accountElement = tree.querySelector(".account-node");
    nodeByElement.set(accountElement, account);

    const gatewayElements = tree.querySelectorAll(".gateway-node");
    nodeByElement.set(gatewayElements[0], gateway1);
    nodeByElement.set(gatewayElements[1], gateway2);

    const deviceElements = tree.querySelectorAll(".device-node");

    gateway1.children.forEach((node, index) => {
        nodeByElement.set(deviceElements[index], node);
    });

    nodeByElement.set(deviceElements[2], gateway2.children[0]);

    // Navigation tree selection and expansion

    tree.addEventListener("click", event => {
        const element = event.target.closest(".tree-node");
        if (!element) return;

        if (element.hasAttribute("aria-expanded")) {
            const expanded = element.getAttribute("aria-expanded") === "true";
            element.setAttribute("aria-expanded", String(!expanded));

            const arrow = element.querySelector(".tree-arrow");
            if (arrow) arrow.textContent = expanded ? "▸" : "▾";
        }

        const node = nodeByElement.get(element);
        if (!node) return;

        tree.querySelectorAll(".tree-node.selected")
            .forEach(item => item.classList.remove("selected"));

        element.classList.add("selected");
        notebookManager.open(node);
    });

    // Notebook tab selection and closing

    workspace.addEventListener("click", event => {
        const tab = event.target.closest(".tab");
        if (!tab || !notebookManager.activeNotebook) return;

        const notebook = notebookManager.activeNotebook;
        const id = tab.dataset.tab;

        if (event.target.closest(".tab-close")) {
            notebook.closeTab(id);
            return;
        }

        notebook.activateTab(id);
    });

    // Search navigation tree

    searchInput.addEventListener("input", () => {
        const query = searchInput.value.toLowerCase().trim();

        tree.querySelectorAll(".tree-node").forEach(node => {
            node.hidden = !node.textContent.toLowerCase().includes(query);
        });
    });

    // Refresh resets navigation search

    document.getElementById("refresh-button").addEventListener("click", () => {
        searchInput.value = "";
        tree.querySelectorAll(".tree-node").forEach(node => {
            node.hidden = false;
        });
    });

    // Filter focuses search field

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

    notebookManager.open(account);
    accountElement.classList.add("selected");
});
