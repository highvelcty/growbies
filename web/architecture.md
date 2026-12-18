# Growbies Web Application Architecture

**Status:** Initial architectural direction  
**Scope:** Django web application, navigation, node workspaces, and plotting integration  
**Implementation approach:** Build incrementally; keep the first release read-only for Growbies
domain data.

## 1. Goals

The web application will provide a persistent, user-configurable interface for exploring Growbies
devices and their data.

The main design ideas are:

- A persistent application shell with a header, a contextual navigation tree, and a main workspace.
- A navigation-tree selector for switching among domain contexts such as Devices, Sessions,
  Projects, and Tags.
- Every selectable node in the navigation tree has its own independent tabbed notebook.
- Each notebook can contain multiple tabs, including a default Info tab and user-created tabs.
- Selecting a different tree node switches the main workspace to that node's notebook.
- Notebook configurations persist across browser sessions.
- Django owns web-application concerns and presentation configuration; Growbies Core remains the
  authority for Growbies domain data.
- Bokeh will be the initial plotting engine, using standalone/embedded plots rather than a separate
  Bokeh Server deployment.

The first implementation should favor a small number of clear components over a large collection
of prematurely separated Django apps.

## 2. High-level architecture

```text
┌──────────────────────────────────────────────────────┐
│                    Browser / Frontend                 │
│                                                      │
│  HTML templates · CSS · JavaScript · BokehJS         │
│  Application shell · Navigation · Interactive plots │
└──────────────────────────┬───────────────────────────┘
                           │ HTTP requests
                           ▼
┌──────────────────────────────────────────────────────┐
│                  Django Web Application               │
│                                                      │
│  Pages and templates · Authentication · Web API      │
│  Workspace configuration · Growbies Core client      │
└──────────────────────────┬───────────────────────────┘
                           │ Growbies Core REST API
                           ▼
┌──────────────────────────────────────────────────────┐
│                    Growbies Core                     │
│                                                      │
│  Domain operations · Data retrieval · Downsampling    │
└──────────────────────────┬───────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────┐
│                     PostgreSQL                        │
│               Growbies domain data                    │
└──────────────────────────────────────────────────────┘
```

### Responsibilities

**Browser / frontend**

- Render the application shell and workspace.
- Handle navigation-tree interactions and node selection.
- Switch between notebooks when a different tree node is selected.
- Render standalone Bokeh plots in the browser.
- Handle browser-side interactions, such as zooming, panning, legend toggles, and plot
  selections.
- Request additional plot data through Django when the visible time range or required resolution
  changes.

**Django web application**

- Serve pages and templates.
- Handle user authentication and web-facing authorization.
- Store user-specific notebook and tab configurations.
- Provide web endpoints for browser requests.
- Communicate with Growbies Core through its REST API.
- Convert retrieved plot data into the structures needed to construct Bokeh plots.

**Growbies Core**

- Remain the authority for Growbies devices and domain data.
- Perform domain-level data retrieval and time-series downsampling.
- Expose the required data through the existing Core REST API.
- Avoid taking on web-interface-specific responsibilities such as user dashboard layouts.

**PostgreSQL**

- Remain the data store for Growbies domain data.
- Be accessed by Growbies Core, not directly by Django for application/domain data.

## 3. Application shell and layout

```plaintext
┌──────────────────────────┬────────────────────────────────────────┐
│                          │                                        │
│     Application pane     │  ┌────────┬──────────┬──────────────┐  │
│                          │  │  Info  │  Tab 2   │   Tab 3      │  │
├──────────────────────────┤  └────────┴──────────┴──────────────┘  │
│                          │                                        │
│     Navigation pane      │                                        │
│                          │                                        │
│  ┌────────────────────┐  │                                        │
│  │ Devices          ▼ │  │                                        │
│  └────────────────────┘  │                                        │
│                          │                                        │
│  ▾ Account               │                                        │
│    ▾ Gateway             │                                        │
│      ├── Device A        │                                        │
│      ├── Device B        │     Selected node's notebook           │
│    ▾ Gateway             │                                        │
│      └── Device C        │                                        │
│                          │                                        │
│                          │                                        │
├──────────────────────────┤                                        │
│                          │                                        │
│  ↻ Refresh  ⚲ Filter     │                                        │
│  ⇅ Sort     ⌕ Search     │                                        │
│                          │                                        │
└──────────────────────────┴────────────────────────────────────────┘
```

### 3.1 Header

The header contains:

- Application menu (hamburger menu).
- Growbies application title.
- Application-level controls, including account, layout, and settings controls.
- The header is application-level; it is distinct from the tabs in the selected node's notebook.

### 3.2 Left navigation panel

The navigation panel contains a **tree selector** and a hierarchical tree.

The selector switches the tree's context. The initial contexts are:

- Devices
- Sessions
- Projects
- Tags

For the Devices context, the initial conceptual structure is:

```text
Account
├── Gateway
│   ├── Device
│   ├── Device
│   └── Device
├── Gateway
│   ├── Device
│   └── Device
└── Gateway
    └── Device
```

Every selectable node in this tree has its own notebook.

This includes, for example:

- Account nodes
- Gateway nodes
- Device nodes

The tree panel also has controls for operations such as:

- Refresh
- Filter
- Sort
- Search

The exact tree behavior and the hierarchies for Sessions, Projects, and Tags can be defined as
those contexts are implemented.

### 3.3 Main workspace

The main workspace displays the notebook associated with the currently selected navigation-tree
node.

Selecting a different node switches the main workspace to that node's notebook.

The notebook is not a single shared collection of tabs. Each node has an independent notebook with
its own tabs, active tab, and configuration.

The workspace should remain independent of the navigation tree's implementation: selecting a
different tree item changes the workspace content without requiring the application shell to be
rebuilt.

## 4. Per-node tabbed notebooks

**Every selectable node in the navigation tree has its own notebook.**

A notebook is associated with both a **user** and a **tree node**.

This is an important architectural distinction: notebooks are not device-specific features. They
are a general workspace capability associated with navigation-tree nodes.

For example:

```text
User
├── Account notebook
│   ├── Info
│   └── Account overview
│
├── Gateway A notebook
│   ├── Info
│   └── Gateway status
│
├── Device A notebook
│   ├── Info
│   ├── Mass history
│   └── Temperature
│
└── Device B notebook
    ├── Info
    └── Weight analysis
```

Each notebook is independent. Adding a tab to Device A does not affect Device B, Gateway A, or
the Account notebook.

Different users can also configure different notebooks for the same underlying node.

Selecting a node in the tree opens that node's notebook in the main workspace. Selecting another
node replaces the displayed notebook with the newly selected node's notebook.

The application does not create a new notebook every time a node is selected. It retrieves and
displays the existing notebook associated with that user-node pair.

### 4.1 Notebook and tab distinction

The notebook is the workspace associated with a tree node. Tabs are individual views within
that notebook.

For example:

```text
Navigation tree:

Account
└── Gateway
    ├── Device A
    └── Device B


Selecting Device A:

┌────────┬──────────────┬─────────────┐
│  Info  │ Mass history │ Temperature │
└────────┴──────────────┴─────────────┘
             Device A notebook


Selecting Device B:

┌────────┬──────────────────┐
│  Info  │ Weight analysis  │
└────────┴──────────────────┘
        Device B notebook
```

The Info view is a tab within the notebook. It is not a separate notebook or a separate
application-level workspace.

### 4.2 Default Info tab

Every node notebook has a default **Info** tab.

The Info tab provides the node's standard information view. Its content depends on the node type.

For example:

- An Account's Info tab displays account information.
- A Gateway's Info tab displays gateway information.
- A Device's Info tab displays device information.

The Info tab is intended to be a permanent tab that users cannot remove.

There may be additional default and non-configurable tabs depending on the node type.

### 4.3 User-created tabs

Users can add tabs to individual node notebooks.

A tab may eventually contain different kinds of content, including:

- Plots
- Information or status views
- Other node-related visualizations
- Analysis views

Users should be able to organize their tabs. The initial tab-management capabilities are expected
to include adding, removing, renaming, and reordering tabs.

Tab operations affect only the notebook in which they are performed.

### 4.4 Persistence

A user's notebook configuration for a node persists across browser sessions.

When the user selects a node, Django loads the notebook configuration associated with that user-node
pair and displays its tabs.

The configuration belongs to the user-node pair:

```text
User
└── Node workspaces
    ├── Account A
    │   ├── Info tab
    │   └── Custom tab configuration
    │
    ├── Gateway A
    │   ├── Info tab
    │   └── Custom tab configuration
    │
    ├── Device A
    │   ├── Info tab
    │   ├── Custom tab configuration
    │   └── Custom tab configuration
    │
    └── Device B
        ├── Info tab
        └── Custom tab configuration
```

The notebook stores **configuration**, not rendered chart objects or live Bokeh model instances.
Bokeh figures are generated when a tab is rendered.

A notebook configuration will likely need fields such as:

- Stable notebook identifier
- User identifier
- Node type
- Growbies Core node identifier
- Active tab identifier
- Tab definitions and their display order

A tab configuration will likely need fields such as:

- Stable tab identifier
- Tab type (for example, `info` or `plot`)
- User-visible title
- Display order
- Type-specific configuration (for example, selected measurements, time range, axes, and
  plot options)

The exact configuration schema should be designed when implementing notebook persistence. It
should be versionable so that the format can evolve.

### 4.5 Node identity and notebook ownership

The notebook system should be generic enough to support different node types.

A notebook must be associated with an identifiable tree node, not merely a node's display name
or its position in the tree.

The association should use the node's type and stable domain identifier.

For example, a Device notebook would be associated with a Device identifier, while a Gateway
notebook would be associated with a Gateway identifier.

This allows the notebook system to work across different navigation contexts without requiring
a separate notebook implementation for each domain type.

The precise representation of node identity in Django remains an implementation decision.

### 4.6 Other tree contexts

The Devices, Sessions, Projects, and Tags contexts all use the same general navigation-tree
and notebook concept.

Every selectable node in these contexts should have its own notebook.

The content and available tabs will naturally differ by node type.

For example, a Session notebook may contain plots and session-specific information, while a
Project notebook may eventually contain analysis views spanning multiple devices and sessions.

The notebook infrastructure should therefore be designed as a general-purpose per-node
workspace system rather than a device-specific implementation.

## 5. Django data ownership and persistence

Django has its own database for web-application data. The current project direction is to use
Django's database (SQLite initially) for Django-managed data such as:

- User accounts and authentication data
- Sessions
- User-specific node notebook configurations
- Notebook tab configurations

Growbies domain data is not copied into Django models. Node identity in a notebook configuration
should be a reference to the corresponding Growbies Core domain identifier, not a second
Django-owned domain record.

This keeps the boundary clear:

- **Growbies Core / PostgreSQL:** devices, gateways, sessions, projects, tags, and measurement
  data.
- **Django database:** users, web sessions, and presentation/workspace configuration.

Django owns the user's presentation of domain objects, not the domain objects themselves.

## 6. Plotting architecture

Bokeh is the initial plotting-engine choice, subject to evaluation with actual Growbies data.

### 6.1 Standalone / embedded Bokeh

Use standalone Bokeh plots embedded in Django-rendered pages. Do not introduce Bokeh Server for
the initial implementation.

In this deployment model:

- Python constructs the Bokeh plot and its initial data.
- Django embeds the generated Bokeh components or plot item in a template.
- BokehJS renders the plot in the browser.
- Custom browser-side behavior uses JavaScript callbacks where needed.
- Django and Growbies Core remain responsible for retrieving additional data.

This avoids adding a separate plotting server and its WebSocket/session infrastructure. It does
not imply that browser rendering itself will necessarily be faster than Bokeh Server; both use
BokehJS. The expected benefit is a simpler deployment and local handling of ordinary browser
interactions.

### 6.2 Separation from data retrieval

Bokeh-specific code should be isolated from the Growbies Core client and data-access logic.

The intended flow for a plot is:

```text
User selects a tree node
          │
          ▼
Django loads the user's notebook for that node
          │
          ▼
User selects a plot tab
          │
          ▼
Django loads the tab's plot configuration
          │
          ▼
Django requests measurement data through Growbies Core REST API
          │
          ▼
Growbies Core retrieves and downsamples the data
          │
          ▼
Django constructs the Bokeh figure
          │
          ▼
Django embeds the standalone plot in the page
          │
          ▼
BokehJS renders and manages browser-side interaction
```

When a user zooms into a smaller time range and a higher-resolution series is needed, the
browser should request the new range through a Django endpoint. Django obtains the data from
Growbies Core and returns it to the browser for updating the plot.

The plotting layer should not connect directly to PostgreSQL, import Growbies ORM models, or
contain domain-data retrieval logic.

### 6.3 Initial plotting evaluation

Start with one real Growbies measurement series and then expand to the cases that matter to
the product.

Evaluate at least:

- Initial rendering time.
- Rendering and interaction with increasing point counts (for example, 1k, 10k, 50k, and
  100k points where practical).
- Memory consumption.
- Zooming and panning responsiveness.
- Synchronized time ranges across plots.
- Multiple measurements and axes.
- Legend-based series visibility.
- Clickable photo/event markers.
- Incremental updates as new telemetry arrives.

The measurements should use representative Growbies data and realistic browser conditions.
Keep Plotly as a possible alternative until Bokeh has been tested against the requirements.

## 7. Initial implementation principles

- **Read-only first:** the initial web application visualizes Growbies data; it does not change
  device configuration or write domain data.
- **Core owns domain behavior:** Django is a client of Growbies Core, not a second domain/business
  layer.
- **No direct domain database access from Django:** domain queries go through the Core REST API.
- **Generic node workspaces:** every selectable navigation-tree node has its own notebook,
  regardless of node type.
- **Independent notebooks:** each user-node pair has its own notebook configuration and tab
  collection.
- **Keep plotting replaceable:** isolate Bokeh so another plotting engine could be adopted
  without redesigning data retrieval or workspace persistence.
- **Use browser-native interaction:** use JavaScript for browser-side events and interaction
  logic where required; keep Django/Python responsible for server-side application logic and
  data retrieval.
- **Avoid premature frontend complexity:** begin with Django templates, CSS, and focused
  JavaScript rather than introducing a large frontend framework without a demonstrated need.
- **Persist configuration, not runtime objects:** store notebook definitions and tab/plot
  settings, then reconstruct the content when displayed.
- **Build incrementally:** establish the shell and generic node notebook before implementing
  advanced dashboard functionality.

## 8. Proposed implementation sequence

1. **Application shell** — establish the base template, header, navigation panel, tree selector,
   and main workspace.
2. **Device navigation** — display the account → gateway → device hierarchy and allow nodes to
   be selected.
3. **Generic node notebook** — establish the notebook concept and display a separate notebook
   for each selected node.
4. **Default Info tab** — implement the permanent Info tab, rendering the appropriate information
   for the selected node type.
5. **Notebook persistence** — create the user/node workspace record and persist notebook and
   tab configuration.
6. **Tab management** — add, remove, rename, and reorder custom tabs within individual notebooks.
7. **First Bokeh plot** — retrieve a real measurement series through Growbies Core and embed it
   in a node's notebook.
8. **Interactive plotting** — add synchronized plots, series controls, photo markers, and live
   updates as needed.
9. **Additional contexts** — flesh out Sessions, Projects, and Tags, using the same generic
   notebook architecture.

Each step should leave the application in a usable state. Avoid implementing advanced dashboard
layout customization before the basic notebook and plotting workflow work end to end.

## 9. Decisions and open questions

### Current architectural decisions

- The website uses a persistent header, left navigation tree, and main workspace.
- The tree selector switches among Devices, Sessions, Projects, and Tags.
- Every selectable node in the navigation tree has its own notebook.
- Notebooks are associated with user-node pairs.
- Selecting a different tree node switches the main workspace to that node's notebook.
- Each notebook contains its own independent set of tabs.
- Each notebook has a default Info tab, which is a tab within the notebook and cannot be removed.
- Users can create and configure additional tabs within individual notebooks.
- Notebook configuration persists across browser sessions.
- The notebook system is generic and is not limited to devices.
- Django stores web-specific state; Growbies Core owns domain data.
- Django retrieves Growbies domain data through the Core REST API, not directly from PostgreSQL.
- Bokeh is the initial plotting engine, using standalone embedding rather than Bokeh Server.

### To be decided during implementation

- The precise Django model and versioned JSON schema for node notebook configuration.
- The generic representation of tree-node identity across different domain types.
- Which tabs are available by default for each node type.
- The detailed format of plot configuration and the browser-to-Django plot-data API.
- Whether and how notebooks are restored when a user opens the same node in multiple browser
  tabs or windows.
- The final set of tab-management and dashboard-layout capabilities.
- Bokeh performance against representative datasets and the required interactions.
- The exact behavior and tree hierarchy for Sessions, Projects, and Tags.

### Ideas

- Add pathing to session for a file hierarchy output in the webapp. This could be encoded into
  the session name, or more formally.
- Consider using Project notebooks as a workspace for heterogeneous analysis involving multiple
  devices, sessions, and other domain objects.

---

This document captures the initial direction. It is a working architecture, not a commitment to
implement every capability in the first release.

