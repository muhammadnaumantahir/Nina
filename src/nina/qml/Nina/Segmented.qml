import QtQuick
import QtQuick.Layouts

// Segmented choice. options: [{ label, value }]. Controlled: bind `current`, handle `picked`.
Rectangle {
    id: root
    property var options: []
    property var current
    signal picked(var value)
    implicitWidth: row.implicitWidth + 8
    implicitHeight: 40
    radius: Theme.radiusControl
    color: Theme.input
    border.color: Theme.line1
    RowLayout {
        id: row
        anchors { fill: parent; margins: 4 }
        spacing: 2
        Repeater {
            model: root.options
            Rectangle {
                readonly property bool on: modelData.value === root.current
                Layout.fillHeight: true
                implicitWidth: lbl.implicitWidth + 20
                activeFocusOnTab: true
                border.color: activeFocus ? Theme.cyan : "transparent"
                Keys.onSpacePressed: root.picked(modelData.value)
                Keys.onReturnPressed: root.picked(modelData.value)
                Accessible.onPressAction: root.picked(modelData.value)
                radius: 9
                color: on ? "#124051" : (m.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
                Behavior on color { ColorAnimation { duration: Theme.durHover } }
                Text {
                    id: lbl; anchors.centerIn: parent; text: modelData.label
                    color: parent.on ? Theme.cyan : Theme.t2
                    font.family: Theme.fontUi; font.pixelSize: 13; font.weight: parent.on ? Font.DemiBold : Font.Medium
                }
                MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.picked(modelData.value) }
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.label
                Accessible.checked: on
            }
        }
    }
}
