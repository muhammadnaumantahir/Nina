import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property bool primary: false
    property bool danger: false
    property bool outline: false       // bordered, no fill until hovered
    property bool dimDisabled: true
    signal clicked()
    implicitHeight: 44
    implicitWidth: label.implicitWidth + (icon ? 66 : 40)
    activeFocusOnTab: true
    opacity: enabled || !dimDisabled ? 1 : 0.5
    Keys.onReturnPressed: if (enabled) clicked()
    Keys.onSpacePressed: if (enabled) clicked()
    radius: Theme.radiusControl
    color: primary ? (mouse.containsMouse ? "#5CDAF4" : Theme.cyan) : (mouse.containsMouse ? Theme.s3 : outline ? "transparent" : Theme.s2)
    border.color: activeFocus ? Theme.t1 : primary ? "transparent" : (danger ? Qt.rgba(1, 0.42, 0.48, 0.3) : Theme.card)
    Behavior on color { ColorAnimation { duration: Theme.durHover } }
    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 10
        Icon { visible: root.icon !== ""; name: root.icon; size: 17; color: root.primary ? "#04232B" : (root.danger ? Theme.err : Theme.t1) }
        Text {
            id: label
            Layout.maximumWidth: Math.max(1, root.width - (root.icon ? 66 : 40))
            elide: Text.ElideMiddle
            textFormat: Text.PlainText
            text: root.text
            color: root.primary ? "#04232B" : (root.danger ? Theme.err : Theme.t1)
            font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: root.clicked() }
    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: clicked()
}
