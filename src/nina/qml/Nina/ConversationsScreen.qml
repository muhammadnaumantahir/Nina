import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Conversations: browse, search and continue saved conversations (design spec, screen 05).
Item {
    id: root
    readonly property string s: Assistant.state
    readonly property bool busy: s === "listening" || s === "thinking" || s === "speaking"
    readonly property bool narrow: width < 1000
    property bool renaming: false
    property bool confirmingDelete: false
    function focusInput() { replyInput.focusInput() }

    component Bar: ScrollBar {
        id: sb
        background: null
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: sb.pressed ? Theme.t3 : Theme.s3; opacity: sb.size < 1 ? 1 : 0 }
    }
    component IconAction: Rectangle {
        property string icon: ""
        property string tip: ""
        signal clicked()
        width: 38; height: 38; radius: 10
        color: m.containsMouse ? Theme.s2 : "transparent"
        Icon { anchors.centerIn: parent; name: parent.icon; size: 18; color: m.containsMouse ? Theme.t1 : Theme.t2 }
        MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.clicked() }
        Accessible.role: Accessible.Button
        Accessible.name: tip
        Accessible.onPressAction: clicked()
    }

    Connections {
        target: Conversations
        function onCurrentChanged() { root.renaming = false; root.confirmingDelete = false }
    }

    // ------------------------------------------------------------ list pane
    Rectangle {
        id: listPane
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        width: root.narrow ? 280 : 340
        color: "transparent"
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.line1 }

        ColumnLayout {
            anchors { fill: parent; leftMargin: 20; rightMargin: 16; topMargin: 8; bottomMargin: 16 }
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: "Conversations"
                    color: Theme.t1
                    font.family: Theme.fontDisplay; font.pixelSize: 24; font.weight: Font.Normal
                }
                AppButton {
                    primary: true; icon: "plus"; text: root.narrow ? "" : "New"
                    implicitHeight: 38; implicitWidth: root.narrow ? 44 : 92
                    onClicked: { Conversations.newConversation(); replyInput.focusInput() }
                    Accessible.name: "New conversation"
                }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 42
                radius: 21
                color: Theme.input
                border.color: searchField.activeFocus ? Qt.rgba(0.18, 0.88, 0.96, 0.55) : Theme.line2
                RowLayout {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 8 }
                    spacing: 10
                    Icon { name: "search"; size: 17; color: Theme.t3 }
                    TextField {
                        id: searchField
                        Layout.fillWidth: true
                        placeholderText: "Search conversations"
                        placeholderTextColor: Theme.t3
                        color: Theme.t1
                        font.family: Theme.fontUi; font.pixelSize: 14
                        background: null
                        selectByMouse: true
                        text: Conversations.query
                        onTextEdited: Conversations.query = text
                        Accessible.name: "Search conversations"
                    }
                    Rectangle {
                        visible: searchField.text.length > 0
                        width: 26; height: 26; radius: 13
                        color: clr.containsMouse ? Theme.s3 : "transparent"
                        Icon { anchors.centerIn: parent; name: "x"; size: 14; color: Theme.t2 }
                        MouseArea { id: clr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { Conversations.query = ""; searchField.text = "" } }
                        Accessible.role: Accessible.Button
                        Accessible.name: "Clear search"
                    }
                }
            }

            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                spacing: 4
                model: Conversations.conversations
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: Bar {}
                delegate: ConversationRow {
                    width: ListView.view.width
                    title: model.title
                    preview: model.preview
                    when: model.when
                    messageCount: model.messageCount
                    selected: model.convId === Conversations.currentId
                    onClicked: Conversations.open(model.convId)
                }
                Column {
                    visible: list.count === 0
                    anchors.centerIn: parent
                    width: parent.width - 24
                    spacing: 8
                    Text {
                        width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                        text: Conversations.query !== "" ? "No matches" : "No conversations yet"
                        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.Medium
                    }
                    Text {
                        width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                        text: Conversations.query !== "" ? "Nothing matches “" + Conversations.query + "”." : "Talk to Nina on Home, or type a message here to begin."
                        color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13; lineHeight: 1.4
                    }
                }
            }
        }
    }

    // ------------------------------------------------------- transcript pane
    Item {
        id: pane
        anchors { left: listPane.right; right: parent.right; top: parent.top; bottom: parent.bottom }

        // header
        Item {
            id: head
            anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 32; rightMargin: 24; topMargin: 8 }
            height: 56
            ColumnLayout {
                visible: !root.renaming
                anchors { left: parent.left; right: actions.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                spacing: 3
                Text {
                    Layout.fillWidth: true
                    text: Conversations.currentTitle; elide: Text.ElideRight
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 22
                }
                Text {
                    visible: Conversations.currentId >= 0
                    text: Conversations.messageCount + (Conversations.messageCount === 1 ? " message" : " messages")
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12
                }
            }
            Rectangle {
                visible: root.renaming
                anchors { left: parent.left; right: actions.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                height: 42; radius: 12; color: Theme.input; border.color: Qt.rgba(0.18, 0.88, 0.96, 0.55)
                TextField {
                    id: renameField
                    anchors { fill: parent; leftMargin: 12; rightMargin: 12 }
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 18
                    background: null; selectByMouse: true
                    onAccepted: { Conversations.rename(Conversations.currentId, text); root.renaming = false }
                    Keys.onEscapePressed: root.renaming = false
                    Accessible.name: "Conversation title"
                }
                onVisibleChanged: if (visible) { renameField.text = Conversations.currentTitle; renameField.forceActiveFocus(); renameField.selectAll() }
            }
            RowLayout {
                id: actions
                visible: Conversations.currentId >= 0
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                spacing: 6
                IconAction { visible: !root.confirmingDelete; icon: root.renaming ? "check" : "edit"; tip: root.renaming ? "Save title" : "Rename conversation"
                    onClicked: { if (root.renaming) { Conversations.rename(Conversations.currentId, renameField.text); root.renaming = false } else root.renaming = true } }
                IconAction { visible: !root.confirmingDelete && !root.renaming; icon: "trash"; tip: "Delete conversation"; onClicked: root.confirmingDelete = true }
                Text { visible: root.confirmingDelete; text: "Delete this conversation?"; color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13 }
                AppButton { visible: root.confirmingDelete; text: "Cancel"; implicitHeight: 36; onClicked: root.confirmingDelete = false }
                AppButton { visible: root.confirmingDelete; text: "Delete"; danger: true; icon: "trash"; implicitHeight: 36
                    onClicked: { root.confirmingDelete = false; Conversations.remove(Conversations.currentId) } }
            }
            Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.line1 }
        }

        // transcript
        ListView {
            id: transcript
            anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: footer.top; leftMargin: 32; rightMargin: 24; topMargin: 8; bottomMargin: 4 }
            clip: true
            spacing: 14
            topMargin: 14; bottomMargin: 14
            model: Conversations.messages
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Bar {}
            readonly property real bubbleMax: Math.min(680, width * 0.78)
            delegate: MessageBubble {
                width: ListView.view.width
                maxWidth: transcript.bubbleMax
                sender: model.sender
                text: model.text
                time: model.time
            }
            onCountChanged: Qt.callLater(function () { transcript.positionViewAtEnd() })
            onHeightChanged: Qt.callLater(function () { transcript.positionViewAtEnd() })

            Column {
                visible: transcript.count === 0
                anchors.centerIn: parent
                spacing: 10
                width: Math.min(parent.width - 40, 420)
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                    text: "Start a conversation"
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 26; font.weight: Font.Light
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    text: "Type below, or press the microphone on Home. Everything you say to Nina is saved here."
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14; lineHeight: 1.45
                }
            }
        }

        // composer
        ColumnLayout {
            id: footer
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 32; rightMargin: 24; bottomMargin: 20 }
            spacing: 10
            RowLayout {
                visible: root.busy
                Layout.fillWidth: true
                spacing: 10
                Rectangle { width: 8; height: 8; radius: 4; color: root.s === "listening" ? Theme.cyan : Theme.violet }
                Text {
                    Layout.fillWidth: true
                    text: root.s === "listening" ? "Nina is listening — finish on Home"
                        : root.s === "thinking" ? "Nina is thinking…" : "Nina is speaking…"
                    color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
                }
                AppButton {
                    visible: root.s !== "listening"
                    text: "Stop"; icon: "stop"; implicitHeight: 34
                    onClicked: root.s === "thinking" ? Assistant.cancel() : Assistant.stopSpeaking()
                }
            }
            PillInput {
                id: replyInput
                Layout.fillWidth: true
                placeholder: Conversations.currentId >= 0 ? "Continue this conversation…" : "Start a new conversation…"
                enabledInput: root.s === "idle" || root.s === "error"
                onSubmitted: function (text) { Assistant.submitText(text) }
            }
        }
    }
}
