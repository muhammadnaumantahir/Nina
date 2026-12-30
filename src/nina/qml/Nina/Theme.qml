pragma Singleton
import QtQuick

// Design tokens from the Nina UI/UX specification (sections 7–8, 12).
QtObject {
    // backgrounds & surfaces
    readonly property color bg0: "#080C13"
    readonly property color bg1: "#111722"
    readonly property color s1: "#111823"
    readonly property color s2: "#172030"
    readonly property color s3: "#262F42"
    readonly property color input: "#0F1520"
    // borders
    readonly property color line1: Qt.rgba(1, 1, 1, 0.06)
    readonly property color line2: Qt.rgba(1, 1, 1, 0.10)
    readonly property color line3: Qt.rgba(1, 1, 1, 0.18)
    readonly property color side: "#0D111A"
    readonly property color bubble: "#163047"
    readonly property color card: "#1E2939"
    // text
    readonly property color t1: "#F2F5FA"
    readonly property color t2: "#B4BFD0"
    readonly property color t3: "#8A94A6"
    readonly property color t4: "#475268"
    // accents
    readonly property color cyan: "#35CEEE"
    readonly property color cyanDeep: "#12A9C4"
    readonly property color violet: "#9A86FF"
    readonly property color violetDeep: "#6B58E8"
    // status
    readonly property color ok: "#3DDC97"
    readonly property color warn: "#F5B84B"
    readonly property color err: "#FF6B7A"
    // type
    readonly property string fontDisplay: "DM Sans"
    readonly property string fontUi: "Inter"
    // metrics
    readonly property int sidebarWidth: 256
    readonly property int sidebarCompact: 216
    readonly property int topBarHeight: 36
    // Space above page headings. Frameless windows already get the title bar's height on top.
    readonly property int pageTop: Qt.platform.os === "windows" ? 30 : 6
    readonly property int radiusControl: 12
    readonly property int radiusCard: 20
    // motion (spec section 12)
    readonly property int durHover: 120
    readonly property int durPanel: 220
    readonly property int durState: 450
    readonly property int durInterrupt: 180
}
