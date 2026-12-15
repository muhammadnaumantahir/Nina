import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

// One transcript entry. "user" aligns right, "assistant" (Nina) aligns left.
Item {
    id: root
    property string sender: "assistant"
    property string text: ""
    property string time: ""
    property real maxWidth: 640
    property bool copied: false
    readonly property bool mine: sender === "user"
    readonly property real padX: 18
    implicitHeight: bubble.height + stamp.height + 6

    // invisible measurer so short messages get a snug bubble
    Text {
        id: measure
        visible: false
        text: root.text
        textFormat: Text.PlainText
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
            width: Math.max(1, Math.min(root.maxWidth - root.padX * 2, Math.ceil(measure.implicitWidth) + 2))
            readOnly: true
            selectByMouse: true
            textFormat: TextEdit.PlainText
            wrapMode: TextEdit.Wrap
            text: root.text
            color: Theme.t1
            selectionColor: Qt.rgba(0.18, 0.88, 0.96, 0.35)
            font.family: Theme.fontUi; font.pixelSize: 15
            Accessible.role: Accessible.StaticText
            Accessible.name: (root.mine ? "You: " : "Nina: ") + root.text
        }
    }
    RowLayout {
        id: stamp
        height: 26
        anchors { top: bubble.bottom; topMargin: 4; left: root.mine ? undefined : parent.left; right: root.mine ? parent.right : undefined; leftMargin: 6; rightMargin: 6 }
        spacing: 10
        Text {
            text: (root.mine ? "You" : "Nina") + (root.time ? " · " + root.time : "")
            color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 11
        }
        Controls.Button {
            objectName: "copyMessage"
            visible: !root.mine
            text: root.copied ? "Copied" : "Copy"
            Accessible.name: root.copied ? "Reply copied" : "Copy Nina’s reply"
            implicitHeight: 24
            leftPadding: 8; rightPadding: 8; topPadding: 2; bottomPadding: 2
            font.family: Theme.fontUi; font.pixelSize: 11
            contentItem: Text {
                text: parent.text; font: parent.font
                verticalAlignment: Text.AlignVCenter
                color: root.copied ? Theme.cyan : Theme.t2
            }
            background: Rectangle {
                radius: 6
                color: parent.hovered || parent.visualFocus ? Theme.s2 : "transparent"
                border.color: parent.visualFocus ? Theme.cyan : Theme.line2
            }
            onClicked: {
                const start = body.selectionStart
                const end = body.selectionEnd
                const cursor = body.cursorPosition
                body.selectAll()
                body.copy()
                if (start === end) body.cursorPosition = cursor
                else if (cursor === start) body.select(end, start)
                else body.select(start, end)
                root.copied = true
                resetCopy.restart()
            }
        }
    }
    Timer { id: resetCopy; interval: 1500; onTriggered: root.copied = false }
}
