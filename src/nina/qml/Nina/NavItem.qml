import QtQuick
import QtQuick.Layouts

// A plain text row in the sidebar.
Rectangle {
    id: root
    property string label: ""
    property bool selected: false
    signal clicked()
    implicitHeight: 40
    radius: Theme.radiusControl
    color: selected ? Theme.s2 : (mouse.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
    border.color: activeFocus ? Theme.cyan : "transparent"
    Behavior on color { ColorAnimation { duration: Theme.durHover } }
    Text {
        anchors { left: parent.left; right: parent.right; leftMargin: 14; rightMargin: 12; verticalCenter: parent.verticalCenter }
        text: root.label
        textFormat: Text.PlainText
        elide: Text.ElideRight
        color: root.selected || mouse.containsMouse ? Theme.t1 : Theme.t2
        font.family: Theme.fontUi; font.pixelSize: 14
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    activeFocusOnTab: true
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.PageTab
    Accessible.name: label
    Accessible.onPressAction: clicked()
}
