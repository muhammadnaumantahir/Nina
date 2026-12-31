import QtQuick
import QtQuick.Controls

Window {
    id: companion
    required property var tools
    required property var assistant
    required property bool enabledView
    readonly property var prefs: tools.options.flags
    readonly property bool expanded: prefs.hud
    readonly property string activity: tools.view.pending ? "Review" : tools.view.busy ? "Working" : assistant.state
    readonly property color accent: tools.view.pending ? "#ffc485" : activity === "speaking" ? "#bfacff" : activity === "error" ? "#ffa2aa" : "#63e8de"
    visible: enabledView && (prefs.orb || expanded)
    width: expanded ? Screen.width : 126
    height: expanded ? Screen.height : 126
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: expanded ? "#09121e" : "transparent"
    onExpandedChanged: if (expanded) { x = Screen.virtualX; y = Screen.virtualY }
    Text {
        visible: companion.expanded
        anchors { top: parent.top; topMargin: 62; horizontalCenter: parent.horizontalCenter }
        text: "N I N A     /     D E S K T O P"
        font.pixelSize: 14; color: companion.accent
    }
    Text {
        visible: companion.expanded
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 120 }
        width: parent.width * 0.72
        horizontalAlignment: Text.AlignHCenter
        text: companion.tools.view.pending ? "Open Desktop tools to review the pending action" :
              companion.assistant.state === "thinking" ? (companion.assistant.streamText || "").slice(-190) :
              (companion.assistant.replyText || "").slice(-190)
        textFormat: Text.PlainText; color: "#c0dbeb"; font.pixelSize: 17
        wrapMode: Text.Wrap; maximumLineCount: 3
    }
    Shortcut { sequence: "Escape"; onActivated: tools.option(expanded ? "hud" : "orb", false) }
    Rectangle {
        anchors.centerIn: parent
        width: expanded ? Math.min(parent.width, parent.height)*0.41 : 102
        height: width
        radius: width/2
        color: "#102537"
        border.color: companion.accent
        Repeater {
            model: 3
            Rectangle {
                required property int index
                anchors.centerIn: parent
                width: parent.width*(0.78+index*0.1); height: width
                radius: width/2; color: "transparent"; border.color: companion.accent
                opacity: 0.25 + index*0.15
                SequentialAnimation on scale {
                    running: companion.visible && !companion.prefs.low_power && companion.activity !== "idle"
                    loops: Animation.Infinite
                    NumberAnimation { to: 1.09; duration: 550 + index*130; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 1; duration: 550 + index*130; easing.type: Easing.InOutSine }
                }
            }
        }
        Column {
            anchors.centerIn: parent
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "NINA"; font.letterSpacing: 3; font.pixelSize: companion.expanded ? 36 : 14; color: "#f7fbff" }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: companion.activity; color: companion.accent; font.pixelSize: companion.expanded ? 20 : 11 }
        }
        MouseArea {
            anchors.fill: parent
            onClicked: companion.tools.showPanel()
            onPressAndHold: if (!companion.expanded) companion.startSystemMove()
        }
    }
    Row {
        visible: companion.expanded
        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 56 }
        spacing: 14
        Button { text: "Voice"; onClicked: companion.assistant.toggleMicrophone() }
        Button { text: "Desktop tools"; onClicked: companion.tools.showPanel() }
        Button { text: "Stop"; onClicked: { companion.tools.stop(); companion.assistant.cancel() } }
        Button { text: "Exit HUD"; onClicked: companion.tools.option("hud",false) }
    }
}
