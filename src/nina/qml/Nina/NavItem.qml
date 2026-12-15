import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

Rectangle {
    id: root
    property string icon: ""
    property string label: ""
    property bool selected: false
    property bool compact: false
    signal clicked()
    implicitHeight: 46
    radius: Theme.radiusControl
    color: selected ? Theme.s2 : (mouse.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
    Behavior on color { ColorAnimation { duration: Theme.durHover; easing.type: Easing.OutCubic } }

    Rectangle {  // active marker
        visible: root.selected
        x: -20; anchors.verticalCenter: parent.verticalCenter
        width: 3; height: parent.height - 22; radius: 1.5
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.cyan }
            GradientStop { position: 1; color: Theme.violet }
        }
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: root.compact ? 0 : 14
        spacing: 14
        Item { visible: root.compact; Layout.fillWidth: true }
        Icon { name: root.icon; size: 20; color: root.selected ? Theme.cyan : (mouse.containsMouse ? Theme.t1 : Theme.t2) }
        Text {
            visible: !root.compact
            Layout.fillWidth: true
            text: root.label
            color: root.selected || mouse.containsMouse ? Theme.t1 : Theme.t2
            font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Medium
        }
        Item { visible: root.compact; Layout.fillWidth: true }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    border.color: activeFocus ? Theme.cyan : "transparent"
    Controls.ToolTip.visible: root.compact && mouse.containsMouse
    Controls.ToolTip.text: root.label
    activeFocusOnTab: true
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.PageTab
    Accessible.name: label
    Accessible.onPressAction: clicked()
}
