import QtQuick

// On/off switch. Controlled: bind `checked`, handle `toggled`.
Rectangle {
    id: root
    property bool checked: false
    property string accessibleName: ""
    signal toggled(bool value)
    width: 46; height: 26; radius: 13
    color: checked ? "#2BCBE2" : Theme.s3
    border.color: checked ? "transparent" : Theme.line2
    opacity: enabled ? 1 : 0.45
    Behavior on color { ColorAnimation { duration: Theme.durHover } }
    Rectangle {
        width: 20; height: 20; radius: 10; y: 3
        x: root.checked ? 23 : 3
        color: root.checked ? "#04232B" : Theme.t2
        Behavior on x { NumberAnimation { duration: Theme.durHover; easing.type: Easing.OutCubic } }
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.toggled(!root.checked) }
    activeFocusOnTab: true
    Keys.onSpacePressed: toggled(!checked)
    Keys.onReturnPressed: toggled(!checked)
    Rectangle { anchors.fill: parent; anchors.margins: -3; radius: 16; color: "transparent"; border.color: Theme.cyan; visible: root.activeFocus }
    Accessible.role: Accessible.CheckBox
    Accessible.name: accessibleName
    Accessible.checked: checked
    Accessible.onToggleAction: toggled(!checked)
}
