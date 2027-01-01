import QtQuick
import QtQuick.Layouts

// A plain text row in the sidebar.
Rectangle {
    id: root
    property string label: ""
    property string glyph: ""
    Icon { visible: !!root.glyph; name: root.glyph; anchors.left: parent.left; anchors.leftMargin: 13; anchors.verticalCenter: parent.verticalCenter; size: 18; color: root.selected ? Theme.cyan : Theme.t2 }
    Rectangle { visible: root.selected; width: 3; height: 22; radius: 2; anchors.verticalCenter: parent.verticalCenter; color: Theme.cyan }
    property bool selected: false
    signal clicked()
    implicitHeight: 43
    radius: Theme.radiusControl
    color: selected ? "#103449" : (mouse.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
    border.color: activeFocus ? Theme.cyan : "transparent"
    Behavior on color { ColorAnimation { duration: Theme.durHover } }
    Text {
        anchors { left: parent.left; right: parent.right; leftMargin: root.glyph ? 44 : 15; rightMargin: 12; verticalCenter: parent.verticalCenter }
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
