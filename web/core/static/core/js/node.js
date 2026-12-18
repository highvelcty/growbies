export class Node {
    constructor({id, type, name, parent = null}) {
        if (id === undefined || id === null) {
            throw new Error("Node requires an id");
        }

        if (!type) {
            throw new Error("Node requires a type");
        }

        this.id = id;
        this.type = type;
        this.name = name;
        this.parent = parent;
        this.children = [];
    }

    addChild(child) {
        if (!(child instanceof Node)) {
            throw new TypeError("Child must be a Node");
        }

        if (child.parent !== null) {
            throw new Error("Node already has a parent");
        }

        child.parent = this;
        this.children.push(child);

        return child;
    }

    get key() {
        return `${this.type}:${this.id}`;
    }
}
