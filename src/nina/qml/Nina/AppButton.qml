import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property bool primary: false
    property bool danger: false
    signal clicked()
    implicitHeight: 44
    implicitWidth: label.implicitWidth + (icon ? 66 : 40)
    activeFocusOnTab: true
    opacity: enabled ? 1 : 0.5
    Keys.onReturnPressed: if (enabled) clicked()
    Keys.onSpacePressed: if (enabled) clicked()
    radius: Theme.radiusControl
    color: primary ? "transparent" : (mouse.containsMouse ? Theme.s3 : Theme.s2)
    border.color: activeFocus ? Theme.cyan : primary ? Qt.rgba(1, 1, 1, 0.25) : (danger ? Qt.rgba(1, 0.42, 0.48, 0.3) : Theme.line2)
    gradient: primary ? grad : null
    Behavior on color { ColorAnimation { duration: Theme.durHover } }
    Gradient {
        id: grad
        orientation: Gradient.Horizontal
        GradientStop { position: 0; color: mouse.containsMouse ? "#5CEBFA" : "#3FE6F8" }
        GradientStop { position: 1; color: "#14B3CF" }
    }
    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 10
        Icon { visible: root.icon !== ""; name: root.icon; size: 17; color: root.primary ? "#04232B" : (root.danger ? Theme.err : Theme.t1) }
        Text {
            id: label
            width: Math.min(implicitWidth, Math.max(1, root.width - (root.icon ? 66 : 40)))
            elide: Text.ElideMiddle
            textFormat: Text.PlainText
            text: root.text
            color: root.primary ? "#04232B" : (root.danger ? Theme.err : Theme.t1)
            font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: clicked()
}
