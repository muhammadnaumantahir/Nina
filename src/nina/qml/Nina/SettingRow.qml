import QtQuick

// A labelled setting: title and help text on the left, the control on the right.
Item {
    id: root
    property string title: ""
    property string description: ""
    default property alias control: slot.data
    implicitHeight: Math.max(68, textCol.implicitHeight + 28, slot.height + 24)

    Column {
        id: textCol
        anchors { left: parent.left; right: slot.left; rightMargin: 28; verticalCenter: parent.verticalCenter }
        spacing: 4
        Text {
            width: parent.width; wrapMode: Text.WordWrap
            text: root.title
            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Medium
        }
        Text {
            visible: root.description !== ""
            width: parent.width; wrapMode: Text.WordWrap; lineHeight: 1.35
            textFormat: Text.PlainText
            text: root.description
            color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13
        }
    }
    Item {
        id: slot
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        width: childrenRect.width
        height: childrenRect.height
    }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line1 }
}
