# Growbies Web Application Architecture

**Status:** Initial architectural direction  
**Scope:** Django web application, navigation, device workspaces, and plotting integration  
**Implementation approach:** Build incrementally; keep the first release read-only for Growbies 
domain data.

## 1. Goals

The web application will provide a persistent, user-configurable interface for exploring Growbies 
devices and their data.

The main design ideas are:

- A persistent application shell with a header, a contextual navigation tree, and a main workspace.
- A navigation-tree selector for switching among domain contexts such as Devices, Sessions, 
  Projects, and Tags.
- A separate tabbed notebook for each selectable item out of the tree. Each device's notebook can
  have its own tabs and plot configurations.
- User-created tabs and their configurations persist across browser sessions.
- Django owns web-application concerns and presentation configuration; Growbies Core remains the
  authority for Growbies domain data.
- Bokeh will be the initial plotting engine, using standalone/embedded plots rather than a separate
  Bokeh Server deployment.

The first implementation should favor a small number of clear components over a large collection of
prematurely separated Django apps.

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
- Handle navigation-tree interactions and tab selection.
- Render standalone Bokeh plots in the browser.
- Handle browser-side interactions, such as zooming, panning, legend toggles, and plot selections.
- Request additional plot data through Django when the visible time range or required resolution 
  changes.

**Django web application**

- Serve pages and templates.
- Handle user authentication and web-facing authorization.
- Store user-specific workspace and tab configuration.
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
│    ▾ Gateway             │           Workspace notebook           │
│      ├── Device A        │                                        │
│      ├── Device B        │                                        │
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
- The header is application-level; it is distinct from the tabs in the selected device's workspace.

### 3.2 Left navigation panel

The navigation panel contains a **tree selector** and a hierarchical tree.

The selector switches the tree's context. The initial contexts are:

- Devices
- Sessions
- Projects
- Tags

For the Devices context, the tree is hierarchical. The initial conceptual structure is:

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

The tree panel also has controls for operations such as:

- Refresh
- Filter
- Sort
- Search

The exact tree behavior and the hierarchies for Sessions, Projects, and Tags can be defined as
those contexts are implemented.

### 3.3 Main workspace

The main workspace displays the content associated with the current selection in the navigation
tree.

For a selected device, the main workspace displays that device's tabbed notebook, described below.

The workspace should remain independent of the navigation tree's implementation: selecting a
different tree item changes the workspace content without requiring the application shell to be
rebuilt.

## 4. Per-device tabbed notebooks

Each selectable device has its own notebook. A notebook is associated with both a **user** and a
**device**.

This is important: the notebook is not a global set of tabs shared by all devices, nor is it a
single configuration stored on the device itself. It is the user's personal workspace for that
device.

For example:

```text
User
├── Device A notebook
│   ├── Info
│   ├── Mass history
│   └── Temperature
│
└── Device B notebook
    ├── Info
    └── Weight analysis
```

Device A and Device B can have completely different tabs and plot configurations. Different users
can also configure different notebooks for the same device.

### 4.1 Default Info tab

Every device notebook has a default **Info** tab. The Info tab provides the device's standard
information view and is intended to be a permanent tab that users cannot remove.

There may be more default and non-configurable tabs per context.

### 4.2 User-created tabs

Users can add tabs to a device notebook. A tab may eventually contain different kinds of content,
including:

- Plots
- Device information or status views
- Other device-related visualizations

Users should be able to organize their tabs. The initial tab-management capabilities are expected
to include adding, removing, renaming, and reordering tabs.

### 4.3 Persistence

A user's notebook configuration for a device persists across browser sessions. When the user
selects that device again, Django loads the saved notebook configuration and displays the
corresponding tabs.

The configuration belongs to the user-device pair:

```text
User
└── Device workspaces
    ├── Device A
    │   ├── Info tab
    │   ├── Custom tab configuration
    │   └── Custom tab configuration
    └── Device B
        ├── Info tab
        └── Custom tab configuration
```

The notebook stores **configuration**, not rendered chart objects or live Bokeh model instances.
Bokeh figures are generated when a tab is rendered.

A tab configuration will likely need fields such as:

- Stable tab identifier
- Tab type (for example, `info` or `plot`)
- User-visible title
- Display order
- Type-specific configuration (for example, selected measurements, time range, axes, and
- plot options)

The exact configuration schema should be designed when implementing tab persistence. It should be
versionable so that the format can evolve.

### 4.4 Other tree contexts

The navigation sketch also identifies Sessions, Projects, and Tags as selectable tree contexts, and
the original concept calls for a default tab per context. The per-device notebook behavior is
established. Whether Sessions, Projects, and Tags receive the same user-customizable, persistent
notebook model should be decided when those contexts are designed; it is not required to implement
the first device notebook.

## 5. Django data ownership and persistence

Django has its own database for web-application data. The current project direction is to use
Django's database (SQLite initially) for Django-managed data such as:

- User accounts and authentication data
- Sessions
- User-specific device workspace configurations

Growbies domain data is not copied into Django models. Device identity in a workspace configuration
should be a reference to the corresponding Growbies Core device identifier, not a second
Django-owned device record.

This keeps the boundary clear:

- **Growbies Core / PostgreSQL:** device and measurement data.
- **Django database:** users, web sessions, and presentation/workspace configuration.

## 6. Plotting architecture

Bokeh is the initial plotting-engine choice, subject to evaluation with actual Growbies data.

### 6.1 Standalone / embedded Bokeh

Use standalone Bokeh plots embedded in Django-rendered pages. Do not introduce Bokeh Server for the
initial implementation.

In this deployment model:

- Python constructs the Bokeh plot and its initial data.
- Django embeds the generated Bokeh components or plot item in a template.
- BokehJS renders the plot and handles normal browser-side interaction.
- Custom browser-side behavior uses JavaScript callbacks where needed.
- Django and Growbies Core remain responsible for retrieving additional data.

This avoids adding a separate plotting server and its WebSocket/session infrastructure. It does not
imply that browser rendering itself will necessarily be faster than Bokeh Server; both use BokehJS.
The expected benefit is a simpler deployment and local handling of ordinary browser interactions.

### 6.2 Separation from data retrieval

Bokeh-specific code should be isolated from the Growbies Core client and data-access logic.

The intended flow for a plot is:

```text
Browser requests a device plot
          │
          ▼
Django loads the user's device-workspace configuration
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

When a user zooms into a smaller time range and a higher-resolution series is needed, the browser
should request the new range through a Django endpoint. Django obtains the data from Growbies Core
and returns it to the browser for updating the plot.

The plotting layer should not connect directly to PostgreSQL, import Growbies ORM models, or
contain domain-data retrieval logic.

### 6.3 Initial plotting evaluation

Start with one real Growbies measurement series and then expand to the cases that matter to the
product.

Evaluate at least:

- Initial rendering time.
- Rendering and interaction with increasing point counts (for example, 1k, 10k, 50k, and 100k
- points where practical).
- Memory consumption.
- Zooming and panning responsiveness.
- Synchronized time ranges across plots.
- Multiple measurements and axes.
- Legend-based series visibility.
- Clickable photo/event markers.
- Incremental updates as new telemetry arrives.

The measurements should use representative Growbies data and realistic browser conditions. Keep
Plotly as a possible alternative until Bokeh has been tested against the requirements.

## 7. Initial implementation principles

- **Read-only first:** the initial web application visualizes Growbies data; it does not change
  device configuration or write domain data.
- **Core owns domain behavior:** Django is a client of Growbies Core, not a second domain/business 
  layer.
- **No direct domain database access from Django:** domain queries go through the Core REST API.
- **Keep plotting replaceable:** isolate Bokeh so another plotting engine could be adopted without
  redesigning data retrieval or workspace persistence.
- **Use browser-native interaction:** use JavaScript for browser-side events and interaction logic
  where required; keep Django/Python responsible for server-side application logic and data
  retrieval.
- **Avoid premature frontend complexity:** begin with Django templates, CSS, and focused JavaScript
  rather than introducing a large frontend framework without a demonstrated need.
- **Persist configuration, not runtime objects:** store tab definitions and plot settings, then
  reconstruct the content when displayed.
- **Build incrementally:** establish the shell and device notebook before implementing a full
  dashboard builder.

## 8. Proposed implementation sequence

1. **Application shell** — establish the base template, header, navigation panel, tree selector, and
   main workspace.
2. **Device navigation** — display the account → gateway → device hierarchy and allow a device to be
   selected.
3. **Basic device notebook** — load a selected device's notebook with its default Info tab.
4. **Notebook persistence** — create the user/device workspace record and persist tab configuration.
5. **Tab management** — add, remove, rename, and reorder custom tabs.
6. **First Bokeh plot** — retrieve a real measurement series through Growbies Core and embed it in a
   device tab.
7. **Interactive plotting** — add synchronized plots, series controls, photo markers, and live
   updates as needed.
8. **Additional contexts** — flesh out Sessions, Projects, and Tags and decide which workspace
   behaviors they should share.

Each step should leave the application in a usable state. Avoid implementing advanced dashboard
layout customization before the basic notebook and plotting workflow work end to end.

## 9. Decisions and open questions

### Current architectural decisions

- The website uses a persistent header, left navigation tree, and main workspace.
- The tree selector switches among Devices, Sessions, Projects, and Tags.
- Each selected device opens its own user-specific tabbed notebook.
- Each device notebook has a default Info tab and supports user-created tabs.
- Device notebook configuration persists across browser sessions.
- Django stores web-specific state; Growbies Core owns domain data.
- Django retrieves Growbies domain data through the Core REST API, not directly from PostgreSQL.
- Bokeh is the initial plotting engine, using standalone embedding rather than Bokeh Server.

### To be decided during implementation

- The exact behavior and tree hierarchy for Sessions, Projects, and Tags.
- Whether non-device contexts also get persistent, user-customizable notebooks.
- The precise Django model and versioned JSON schema for tab configuration.
- The detailed format of plot configuration and the browser-to-Django plot-data API.
- Whether and how tabs are restored when a user opens the same device in multiple browser tabs or
  windows.
- The final set of tab-management and dashboard-layout capabilities.
- Bokeh performance against representative datasets and the required interactions.

### Ideas

- Add pathing to session for a file hierarchy output in the webapp. This could be encoded into the
  session name, or more formally. 

---

This document captures the initial direction. It is a working architecture, not a commitment to
implement every capability in the first release.
