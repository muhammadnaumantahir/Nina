import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    property alias text: field.text
    property string placeholder: "Type a message to Nina…"
    property bool enabledInput: true
    signal submitted(string text)
    function focusInput() { field.forceActiveFocus() }
    implicitHeight: 58
    radius: height / 2
    color: Theme.s1
    border.color: field.activeFocus ? Qt.rgba(0.18, 0.88, 0.96, 0.55) : Theme.line2
    border.width: 1
    opacity: enabledInput ? 1 : 0.5
    Behavior on border.color { ColorAnimation { duration: Theme.durHover } }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 22
        anchors.rightMargin: 9
        spacing: 14
        Icon { name: "type"; size: 20; color: Theme.t3 }
        TextField {
            id: field
            Layout.fillWidth: true
            enabled: root.enabledInput
            placeholderText: root.placeholder
            placeholderTextColor: Theme.t3
            color: Theme.t1
            font.family: Theme.fontUi
            font.pixelSize: 15
            background: null
            selectByMouse: true
            onAccepted: root.send()
            Accessible.name: "Message to Nina"
        }
        Rectangle {
            id: sendBtn
            width: 40; height: 40; radius: 20
            readonly property bool ready: field.text.trim().length > 0 && root.enabledInput
            color: ready ? "#2BCBE2" : Theme.s3
            Behavior on color { ColorAnimation { duration: Theme.durHover } }
            Icon { anchors.centerIn: parent; name: "up"; size: 18; strokeWidth: 2; color: parent.ready ? "#04232B" : Theme.t3 }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.send() }
            Accessible.role: Accessible.Button
            Accessible.name: "Send message"
        }
    }
    function send() {
        var t = field.text.trim()
        if (t.length > 0 && enabledInput) { submitted(t); field.text = "" }
    }
}
