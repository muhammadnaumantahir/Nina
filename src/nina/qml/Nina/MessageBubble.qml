import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

// One transcript entry. Your messages sit in a bubble on the right; Nina's are plain text.
Item {
    id: root
    property string sender: "assistant"
    property string text: ""
    property string time: ""
    property real maxWidth: 640
    property bool copied: false
    readonly property bool mine: sender === "user"
    readonly property real padX: mine ? 18 : 0
    implicitHeight: bubble.height + (mine ? 0 : stamp.height + 2)

    // invisible measurer so short messages get a snug bubble
    Text {
        id: measure
        visible: false
        text: root.text
        textFormat: Text.PlainText
        font.family: Theme.fontUi; font.pixelSize: 15
    }

    HoverHandler { id: hover }

    Rectangle {
        id: bubble
        anchors { top: parent.top; left: root.mine ? undefined : parent.left; right: root.mine ? parent.right : undefined }
        width: body.width + root.padX * 2
        height: body.height + (root.mine ? 28 : 4)
        radius: 16
        bottomRightRadius: root.mine ? 4 : 16
        color: root.mine ? Theme.bubble : "transparent"

        TextEdit {
            id: body
            x: root.padX; y: root.mine ? 14 : 2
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
        visible: !root.mine
        height: 24
        anchors { top: bubble.bottom; topMargin: 2; left: root.mine ? undefined : parent.left; right: root.mine ? parent.right : undefined; leftMargin: -8 }
        spacing: 10
        Controls.Button {
            objectName: "copyMessage"
            visible: !root.mine
            opacity: hover.hovered || activeFocus || root.copied ? 1 : 0
            text: root.copied ? "Copied" : "Copy"
            Accessible.name: root.copied ? "Reply copied" : "Copy Nina’s reply"
            implicitHeight: 24
            leftPadding: 8; rightPadding: 8; topPadding: 2; bottomPadding: 2
            font.family: Theme.fontUi; font.pixelSize: 11
            contentItem: Text {
                text: parent.text; font: parent.font
                verticalAlignment: Text.AlignVCenter
                color: root.copied ? Theme.cyan : Theme.t3
            }
            background: Rectangle {
                radius: 6
                color: parent.hovered || parent.visualFocus ? Theme.s2 : "transparent"
                border.color: parent.visualFocus ? Theme.cyan : "transparent"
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
