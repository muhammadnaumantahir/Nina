pragma Singleton
import QtQuick

// Design tokens from the Nina UI/UX specification (sections 7–8, 12).
QtObject {
    // backgrounds & surfaces
    readonly property color bg0: "#090C12"
    readonly property color bg1: "#111722"
    readonly property color s1: "#161D2A"
    readonly property color s2: "#1C2433"
    readonly property color s3: "#262F42"
    readonly property color input: "#0F1520"
    // borders
    readonly property color line1: Qt.rgba(1, 1, 1, 0.06)
    readonly property color line2: Qt.rgba(1, 1, 1, 0.10)
    readonly property color line3: Qt.rgba(1, 1, 1, 0.18)
    // text
    readonly property color t1: "#F2F5FA"
    readonly property color t2: "#A8B2C4"
    readonly property color t3: "#6C788E"
    readonly property color t4: "#475268"
    // accents
    readonly property color cyan: "#2FE0F5"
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
    readonly property int sidebarWidth: 272
    readonly property int sidebarCompact: 56
    readonly property int topBarHeight: 64
    readonly property int radiusControl: 12
    readonly property int radiusCard: 20
    // motion (spec section 12)
    readonly property int durHover: 120
    readonly property int durPanel: 220
    readonly property int durState: 450
    readonly property int durInterrupt: 180
}
