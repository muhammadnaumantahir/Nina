pragma Singleton
import QtQuick

// 24×24 stroke icons (rounded caps/joins). Filled icons: stop, pause, play.
QtObject {
    readonly property var paths: ({
        "tools": "M2 7L12 2L22 7L12 12Z M2 12L12 17L22 12 M2 17L12 22L22 17",
        "home": "M3 11l9-8 9 8 M5 10v10h14V10 M10 20v-6h4v6",
        "chat": "M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.4A8 8 0 1 1 21 12z",
        "graph": "M8 8l8 4 M8 16l8-4 M8 8v8 M8 6a2 2 0 1 0 0 4a2 2 0 1 0 0-4 M8 14a2 2 0 1 0 0 4a2 2 0 1 0 0-4 M18 10a2 2 0 1 0 0 4a2 2 0 1 0 0-4",
        "history": "M3 12a9 9 0 1 0 3-6.7 M3 4v4h4 M12 8v4l3 2",
        "settings": "M4 7h10 M18 7h2 M14 7a2 2 0 1 0 4 0a2 2 0 1 0-4 0 M4 17h2 M10 17h10 M6 17a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
        "mic": "M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0z M5 11a7 7 0 0 0 14 0 M12 18v3",
        "micoff": "M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0z M5 11a7 7 0 0 0 14 0 M12 18v3 M3 3l18 18",
        "stop": "M9.5 7h5a2.5 2.5 0 0 1 2.5 2.5v5a2.5 2.5 0 0 1-2.5 2.5h-5A2.5 2.5 0 0 1 7 14.5v-5A2.5 2.5 0 0 1 9.5 7z",
        "pause": "M8.2 5.5h1.2a.8.8 0 0 1 .8.8v11.4a.8.8 0 0 1-.8.8H8.2a.8.8 0 0 1-.8-.8V6.3a.8.8 0 0 1 .8-.8z M14.6 5.5h1.2a.8.8 0 0 1 .8.8v11.4a.8.8 0 0 1-.8.8h-1.2a.8.8 0 0 1-.8-.8V6.3a.8.8 0 0 1 .8-.8z",
        "play": "M8 5.5l11 6.5-11 6.5z",
        "up": "M12 19V5 M6 11l6-6 6 6",
        "type": "M5 6V4h14v2 M12 4v16 M9 20h6",
        "speaker": "M4 9v6h4l5 4V5L8 9z M16.5 8.5a5 5 0 0 1 0 7 M19 6a8.5 8.5 0 0 1 0 12",
        "x": "M6 6l12 12 M18 6L6 18",
        "minus": "M5 12h14",
        "square": "M6.5 5.5h11a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1v-11a1 1 0 0 1 1-1z",
        "check": "M5 12.5l4.5 4.5L19 7",
        "alert": "M12 3.5l9.5 16.5h-19z M12 10v4.5 M12 17.5v.3",
        "right": "M9 6l6 6-6 6",
        "down": "M6 9l6 6 6-6",
        "plus": "M12 5v14 M5 12h14",
        "search": "M10.5 4a6.5 6.5 0 1 0 0 13a6.5 6.5 0 1 0 0-13z M20 20l-4.8-4.8",
        "trash": "M4 7h16 M9 7V4h6v3 M6 7l1 13h10l1-13 M10 11v6 M14 11v6",
        "edit": "M4 20h4L19 9l-4-4L4 16z M13.5 6.5l4 4"
    })
    function get(name) { return paths[name] || "" }
}
