import QtQuick
import QtQuick.Controls

// Single-line text input. Emits `committed` on Enter or when focus leaves.
Rectangle {
    id: root
    property alias text: field.text
    property string placeholder: ""
    property bool password: false
    property bool valid: true
    property string accessibleName: ""
    signal committed(string text)
    function clear() { field.text = "" }
    implicitWidth: 300
    implicitHeight: 42
    radius: Theme.radiusControl
    color: Theme.input
    opacity: enabled ? 1 : 0.45
    border.color: !valid ? Qt.rgba(1, 0.42, 0.48, 0.7) : (field.activeFocus ? Qt.rgba(0.18, 0.88, 0.96, 0.55) : Theme.line2)
    Behavior on border.color { ColorAnimation { duration: Theme.durHover } }
    TextField {
        id: field
        anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
        placeholderText: root.placeholder
        placeholderTextColor: Theme.t3
        color: Theme.t1
        font.family: Theme.fontUi; font.pixelSize: 14
        echoMode: root.password ? TextInput.Password : TextInput.Normal
        passwordCharacter: "•"
        background: null
        selectByMouse: true
        onEditingFinished: root.committed(text)
        Accessible.name: root.accessibleName
    }
}
