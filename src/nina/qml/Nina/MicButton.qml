import QtQuick

// Hero microphone button. kind: idle | listening | speaking | muted | error
Item {
    id: root
    property string kind: "idle"
    property real size: 88
    property string caption: ""
    property string accessibleName: "Microphone"
    signal clicked()
    implicitWidth: size
    implicitHeight: size + (caption !== "" ? 28 : 0)

    readonly property bool lit: kind === "listening" || kind === "speaking"
    readonly property string iconName: kind === "listening" ? "stop" : (kind === "muted" ? "micoff" : (kind === "error" ? "alert" : "mic"))

    // soft ambient fill behind the lit button (no ring, no neon border)
    Rectangle {
        anchors.centerIn: disc
        width: root.size * 1.45; height: width; radius: width / 2
        color: root.kind === "speaking" ? Theme.violet : Theme.cyan
        opacity: root.lit ? 0.10 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.durState; easing.type: Easing.InOutQuad } }
    }
    Rectangle {
        id: disc
        width: root.size; height: root.size
        anchors.horizontalCenter: parent.horizontalCenter
        radius: width / 2
        border.color: root.lit ? Qt.rgba(1, 1, 1, 0.3) : (mouse.containsMouse ? Theme.line3 : Theme.line2)
        scale: mouse.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: 90; easing.type: Easing.OutQuad } }
        gradient: Gradient {
            GradientStop { position: 0; color: root.kind === "listening" ? "#52EBFF" : root.kind === "speaking" ? "#B3A4FF" : "#232E43" }
            GradientStop { position: 1; color: root.kind === "listening" ? "#17AECB" : root.kind === "speaking" ? "#6B58E8" : "#151C29" }
        }
        Icon {
            anchors.centerIn: parent
            name: root.iconName
            size: root.size * 0.39
            strokeWidth: 1.7
            color: root.kind === "listening" ? "#04232B" : root.kind === "speaking" ? "#120C3A"
                 : root.kind === "muted" ? Theme.t3 : root.kind === "error" ? Theme.err : Theme.cyan
        }
    }
    Text {
        visible: root.caption !== ""
        anchors.top: disc.bottom; anchors.topMargin: 10
        anchors.horizontalCenter: parent.horizontalCenter
        text: root.caption
        color: Theme.t3
        font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.Medium
    }
    MouseArea { id: mouse; anchors.fill: disc; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    activeFocusOnTab: true
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: accessibleName
    Accessible.onPressAction: clicked()
}
