"""Server-side widget manifest registry."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class WidgetDefinition:
    id: str
    name: str
    description: str
    icon: str
    module_url: str
    default_width: int = 4
    default_height: int = 4
    category: str = "General"


WIDGETS = [
    WidgetDefinition(
        "connection",
        "HA Connection",
        "Connect with an instance URL and access token.",
        "plug-zap",
        "/static/widgets/connection.js",
        4,
        5,
        "Core",
    ),
    WidgetDefinition(
        "states",
        "Entity Explorer",
        "Search live entity state and attributes.",
        "list-tree",
        "/static/widgets/states.js",
        8,
        6,
        "Explore",
    ),
    WidgetDefinition(
        "events",
        "Event Stream",
        "Inspect state_changed and other subscribed events.",
        "radio-tower",
        "/static/widgets/events.js",
        6,
        6,
        "Explore",
    ),
    WidgetDefinition(
        "action",
        "Action Console",
        "Call a Home Assistant action with an explicit confirmation.",
        "play",
        "/static/widgets/action.js",
        6,
        6,
        "Operate",
    ),
    WidgetDefinition(
        "chart",
        "Live State Chart",
        "Plot numeric state_changed events with Chart.js.",
        "chart-no-axes-combined",
        "/static/widgets/chart.js",
        6,
        6,
        "Visualize",
    ),
    WidgetDefinition(
        "template",
        "Template Lab",
        "Render Home Assistant Jinja templates.",
        "braces",
        "/static/widgets/template.js",
        6,
        5,
        "Develop",
    ),
    WidgetDefinition(
        "request",
        "REST Request Builder",
        "Send documented REST requests and inspect the raw response.",
        "send",
        "/static/widgets/request.js",
        6,
        7,
        "Develop",
    ),
]

DEFAULT_LAYOUT = [
    {"widget": "connection", "x": 0, "y": 0, "w": 4, "h": 5},
    {"widget": "states", "x": 4, "y": 0, "w": 8, "h": 6},
    {"widget": "events", "x": 0, "y": 6, "w": 6, "h": 6},
    {"widget": "action", "x": 6, "y": 6, "w": 6, "h": 6},
]


def widget_manifest():
    return {"widgets": [asdict(widget) for widget in WIDGETS], "default_layout": DEFAULT_LAYOUT}

