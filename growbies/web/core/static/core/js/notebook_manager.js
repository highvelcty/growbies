import { Notebook } from "./notebook.js";

export class NotebookManager {
    constructor(workspace) {
        this.workspace = workspace;
        this.notebooks = new Map();
        this.activeNotebook = null;
    }

    open(node) {
        let notebook = this.notebooks.get(node.key);

        if (!notebook) {
            notebook = new Notebook(node);
            this.notebooks.set(node.key, notebook);
            this.workspace.appendChild(notebook.element);
        }

        if (this.activeNotebook) {
            this.activeNotebook.element.hidden = true;
        }

        notebook.element.hidden = false;
        this.activeNotebook = notebook;

        return notebook;
    }
}
