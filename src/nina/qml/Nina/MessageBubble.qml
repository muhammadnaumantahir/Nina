import QtQuick
import QtQuick.Layouts

// One transcript entry. "user" aligns right, "assistant" (Nina) aligns left.
Item {
    id: root
    property string sender: "assistant"
    property string text: ""
    property string time: ""
    property real maxWidth: 640
    readonly property bool mine: sender === "user"
    readonly property real padX: 18
    implicitHeight: bubble.height + stamp.height + 6

    // invisible measurer so short messages get a snug bubble
    Text {
        id: measure
        visible: false
        text: root.text
        font.family: Theme.fontUi; font.pixelSize: 15
    }

    Rectangle {
        id: bubble
        anchors { top: parent.top; left: root.mine ? undefined : parent.left; right: root.mine ? parent.right : undefined }
        width: body.width + root.padX * 2
        height: body.height + 28
        radius: 18
        color: root.mine ? Qt.rgba(0.18, 0.88, 0.96, 0.10) : Theme.s1
        border.color: root.mine ? Qt.rgba(0.18, 0.88, 0.96, 0.28) : Theme.line1

        TextEdit {
            id: body
            x: root.padX; y: 14
            width: Math.min(root.maxWidth - root.padX * 2, Math.ceil(measure.implicitWidth) + 2)
            readOnly: true
            selectByMouse: true
            wrapMode: TextEdit.Wrap
            text: root.text
            color: Theme.t1
            selectionColor: Qt.rgba(0.18, 0.88, 0.96, 0.35)
            font.family: Theme.fontUi; font.pixelSize: 15
            Accessible.role: Accessible.StaticText
            Accessible.name: (root.mine ? "You: " : "Nina: ") + root.text
        }
    }
    Text {
        id: stamp
        anchors { top: bubble.bottom; topMargin: 6; left: root.mine ? undefined : parent.left; right: root.mine ? parent.right : undefined; leftMargin: 6; rightMargin: 6 }
        text: (root.mine ? "You" : "Nina") + " · " + root.time
        color: Theme.t4
        font.family: Theme.fontUi; font.pixelSize: 11
    }
}
