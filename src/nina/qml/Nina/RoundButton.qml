import QtQuick
import QtQuick.Controls

// Secondary circular control (Mute, Cancel, Pause, Stop).
Item {
    id: root
    property string icon: ""
    property string caption: ""
    property bool active: false
    property string accessibleName: caption
    signal clicked()
    implicitWidth: 64
    implicitHeight: 56 + (caption !== "" ? 28 : 0)

    Rectangle {
        id: disc
        width: 56; height: 56
        anchors.horizontalCenter: parent.horizontalCenter
        radius: 28
        color: root.active ? Qt.rgba(0.96, 0.72, 0.29, 0.08) : (mouse.containsMouse ? Theme.s2 : Theme.s1)
        border.color: root.active ? Qt.rgba(0.96, 0.72, 0.29, 0.4) : (activeFocus ? Theme.cyan : Theme.line2)
        scale: mouse.pressed ? 0.96 : 1
        Behavior on scale { NumberAnimation { duration: 90; easing.type: Easing.OutQuad } }
        Behavior on color { ColorAnimation { duration: Theme.durHover } }
        Icon { anchors.centerIn: parent; name: root.icon; size: 22; color: root.active ? Theme.warn : Theme.t1 }
    }
    Text {
        visible: root.caption !== ""
        anchors.top: disc.bottom; anchors.topMargin: 10
        anchors.horizontalCenter: parent.horizontalCenter
        text: root.caption
        color: Theme.t3
        font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.Medium
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    activeFocusOnTab: true
    Keys.onSpacePressed: clicked()
    Accessible.role: Accessible.Button
    Accessible.name: accessibleName
    Accessible.onPressAction: clicked()
}
