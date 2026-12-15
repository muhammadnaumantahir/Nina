import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// One workspace for demo, local models, and API providers.
Item {
    id: root
    readonly property string s: Assistant.state
    readonly property bool voiceUnavailable: Assistant.voicePreviewOnly
    readonly property string providerId: Settings.values["ai.providerId"] || ""
    readonly property bool preview: providerId === ""
    readonly property bool localRoute: providerId === "ollama"
    readonly property bool cloudAllowed: !!Settings.values["ai.cloudApproved"]
    readonly property string model: Settings.values["ai.model"] || ""
    readonly property string routeTitle: preview ? "Demo preview"
        : (localRoute ? "On device" : Settings.currentProvider.display_name || "API provider")
    readonly property string routeDetail: preview ? "Sample replies · no model connected"
        : !model ? "Choose a model to start"
        : Settings.currentProvider.credential_required && !Settings.hasApiKey ? "Add your API key"
        : !localRoute && !cloudAllowed ? "Cloud requests are off" : model
    readonly property bool compactWorkspace: width < 850 || height < 660
    readonly property bool readyForText: s === "idle" || s === "error"
    property string initialDraft: ""
    signal draftEdited(string value)
    signal openModelSetup()
    signal openVoiceSettings()
    function focusInput() { prompt.forceActiveFocus() }
    function clearDraft() { prompt.text = ""; root.draftEdited("") }
    function resetDraft() { clearDraft(); focusInput() }
    function startNewChat() {
        if (!readyForText) return
        Conversations.newConversation()
        if (s === "error") Assistant.dismissError()
        resetDraft()
    }
    Component.onCompleted: prompt.text = initialDraft

    component Label: Text {
        color: Theme.t3
        font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.1
        font.capitalization: Font.AllUppercase
        textFormat: Text.PlainText
    }

    component ConsoleButton: Controls.Button {
        id: action
        property bool primary: false
        implicitHeight: 33
        leftPadding: 12; rightPadding: 12
        focusPolicy: Qt.StrongFocus
        font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
        Accessible.name: text
        contentItem: Text {
            text: action.text; font: action.font
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            color: !action.enabled ? "#8D9BB6" : (action.primary ? "#0D2630" : "#DDEAF8")
            textFormat: Text.PlainText
        }
        background: Rectangle {
            radius: 9
            color: action.primary && action.enabled ? (action.hovered ? "#ADFAFA" : "#78E7F2")
                                                    : (action.hovered && action.enabled ? "#263952" : "#17263A")
            border.color: action.visualFocus ? "#B2F3FC" : (action.primary && action.enabled ? "#A5F4FA" : "#30445D")
            border.width: action.visualFocus ? 2 : 1
        }
    }

    AmbientWash {
        anchors.fill: parent
        tint: (s === "thinking" || s === "speaking") ? Theme.violet : Theme.cyan
        strength: s === "listening" ? 0.14 : (s === "idle" ? 0.10 : 0.12)
    }

    Item {
        id: textWorkspace
        objectName: "homeTextWorkspace"
        anchors.fill: parent

        ColumnLayout {
            id: workspaceLayout
            anchors {
                top: parent.top; bottom: parent.bottom
                topMargin: root.compactWorkspace ? 14 : 24
                bottomMargin: root.compactWorkspace ? 14 : 28
                horizontalCenter: parent.horizontalCenter
            }
            width: Math.max(0, Math.min(parent.width - (root.compactWorkspace ? 32 : 72), 1056))
            spacing: root.compactWorkspace ? 10 : 16

            Rectangle {
                Layout.fillWidth: true
                visible: textTranscript.count === 0
                Layout.preferredHeight: root.compactWorkspace ? 96 : 140
                radius: 23
                border.color: Qt.rgba(0.52, 0.65, 1, 0.21)
                clip: true
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#152B3C" }
                    GradientStop { position: 0.54; color: "#17213B" }
                    GradientStop { position: 1; color: "#201B38" }
                }

                RibbonField {
                    anchors { right: parent.right; verticalCenter: parent.verticalCenter; rightMargin: -35 }
                    width: Math.min(parent.width * 0.40, 400); height: parent.height + 46
                    vizState: root.s
                    level: 0
                    reduceMotion: Settings.values["general.reduceMotion"]
                    opacity: root.width < 600 ? 0.28 : 0.78
                }
                Rectangle {
                    anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
                    width: 3
                    color: "#58DCEE"
                }
                ColumnLayout {
                    anchors { left: parent.left; verticalCenter: parent.verticalCenter
                              leftMargin: root.compactWorkspace ? 22 : 30 }
                    width: parent.width - 44
                    spacing: 5
                    Label { color: "#A6D8ED"; text: "Your desktop assistant" }
                    Text {
                        Layout.fillWidth: true
                        text: "What can I help you with?"
                        color: Theme.t1; font.family: Theme.fontDisplay
                        font.pixelSize: root.compactWorkspace ? 26 : 36
                        font.weight: Font.DemiBold; font.letterSpacing: -0.7
                        elide: Text.ElideRight
                    }
                    Text {
                        visible: !root.compactWorkspace
                        text: "Ask a question, start a plan, or talk it through."
                        color: "#B6C6DD"; font.family: Theme.fontUi; font.pixelSize: 13
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 0
                radius: 23
                color: "#101722"
                border.color: Theme.line2

                ColumnLayout {
                    anchors {
                        fill: parent
                        leftMargin: root.compactWorkspace ? 13 : 22
                        rightMargin: root.compactWorkspace ? 13 : 22
                        topMargin: root.compactWorkspace ? 10 : 13
                        bottomMargin: root.compactWorkspace ? 10 : 14
                    }
                    spacing: root.compactWorkspace ? 7 : 11

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 9
                        Rectangle {
                            Layout.preferredWidth: 31; Layout.preferredHeight: 31
                            radius: 10
                            color: "#1B2B3C"; border.color: "#2C4960"
                            Icon { anchors.centerIn: parent; name: "chat"; size: 15; color: "#8EE4F2" }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: Conversations.currentId < 0 ? "Conversation" : Conversations.currentTitle
                            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 14
                            font.weight: Font.DemiBold; elide: Text.ElideRight
                        }
                        ConsoleButton {
                            text: "+ New chat"
                            enabled: root.readyForText
                            Accessible.name: "New chat"
                            Controls.ToolTip.visible: hovered && Settings.values["general.showShortcutHints"]
                            Controls.ToolTip.text: "New chat (Ctrl+N)"
                            onClicked: root.startNewChat()
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 50
                        radius: 12
                        color: "#141F2E"
                        border.color: "#283A4C"
                        RowLayout {
                            anchors { fill: parent; leftMargin: 12; rightMargin: 8 }
                            spacing: 10
                            Rectangle {
                                width: 7; height: 7; radius: 4
                                color: root.preview ? "#9EAAC2" : root.localRoute ? "#78E7F2" : "#C5B8FF"
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                Text {
                                    Layout.fillWidth: true
                                    text: root.routeTitle
                                    textFormat: Text.PlainText; elide: Text.ElideRight
                                    color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: root.routeDetail
                                    textFormat: Text.PlainText; elide: Text.ElideRight
                                    color: "#A9B7CC"; font.family: Theme.fontUi; font.pixelSize: 11
                                }
                            }
                            ConsoleButton {
                                objectName: "homeModelSetup"
                                text: root.preview ? "Set up AI" : "Model settings"
                                onClicked: root.openModelSetup()
                            }
                        }
                    }
                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line1 }

                    ListView {
                        id: textTranscript
                        objectName: "homeTextTranscript"
                        Layout.fillWidth: true; Layout.fillHeight: true
                        Layout.minimumHeight: 0
                        model: Conversations.messages
                        clip: true
                        spacing: 10
                        topMargin: 5; bottomMargin: 7
                        boundsBehavior: Flickable.StopAtBounds
                        Controls.ScrollBar.vertical: Controls.ScrollBar { policy: Controls.ScrollBar.AsNeeded }
                        onCountChanged: Qt.callLater(function () {
                            if (textTranscript.visible) textTranscript.positionViewAtEnd()
                        })
                        delegate: MessageBubble {
                            width: ListView.view.width - 10
                            maxWidth: Math.min(740, width * 0.88)
                            sender: model.sender
                            text: model.text
                            time: model.time
                        }

                        ColumnLayout {
                            visible: textTranscript.count === 0
                            anchors.centerIn: parent
                            width: Math.max(0, Math.min(parent.width - 14, 520))
                            spacing: 9
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                text: "Start a conversation"
                                color: Theme.t1; font.family: Theme.fontDisplay
                                font.pixelSize: root.compactWorkspace ? 23 : 29
                            }
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                text: root.preview ? "Try a starter below. Preview uses sample replies." : "Type a message or pick a starter below."
                                color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
                            }
                            RowLayout {
                                visible: root.width >= 570 && textTranscript.height >= 110
                                enabled: root.readyForText && prompt.text.trim().length === 0
                                Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 3
                                spacing: 7
                                ConsoleButton {
                                    text: "Plan my week"
                                    onClicked: { prompt.useStarter("Help me plan my week.") }
                                }
                                ConsoleButton {
                                    text: "Explain a concept"
                                    onClicked: { prompt.useStarter("Help me understand ") }
                                }
                                ConsoleButton {
                                    text: "Draft a message"
                                    onClicked: { prompt.useStarter("Help me write a message to ") }
                                }
                            }
                        }
                    }

                    RowLayout {
                        visible: root.s === "thinking" || root.s === "error" || root.s === "listening" || root.s === "speaking"
                        Layout.fillWidth: true
                        spacing: 10
                        Label {
                            visible: root.s === "thinking" || root.s === "speaking"
                            Layout.fillWidth: true
                            text: root.s === "speaking" ? "Nina is speaking" : "Nina is preparing a reply"
                            color: "#C5B8FF"
                        }
                        Text {
                            visible: root.s === "error" || root.s === "listening"
                            Layout.fillWidth: true
                            Layout.maximumHeight: 39
                            text: root.s === "error" ? Assistant.errorMessage
                                : Assistant.partialText || ("Listening…  " + Assistant.elapsedText)
                            textFormat: Text.PlainText
                            color: root.s === "error" ? "#FFA7AF" : "#8CE7F4"; font.family: Theme.fontUi; font.pixelSize: 12
                            wrapMode: Text.WordWrap; elide: Text.ElideRight; maximumLineCount: 2
                        }
                        ConsoleButton {
                            visible: root.s === "speaking"
                            text: Assistant.paused ? "Resume" : "Pause"
                            onClicked: Assistant.togglePause()
                        }
                        ConsoleButton {
                            visible: root.s === "error" && !root.preview
                            text: "Model settings"
                            onClicked: root.openModelSetup()
                        }
                        ConsoleButton {
                            text: root.s === "error" ? "Dismiss" : root.s === "speaking" ? "Stop" : "Cancel"
                            onClicked: {
                                if (root.s === "error") Assistant.dismissError()
                                else if (root.s === "speaking") Assistant.stopSpeaking()
                                else Assistant.cancel()
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: root.compactWorkspace ? 54 : 64
                        radius: 15
                        color: "#0B131F"
                        border.color: prompt.activeFocus ? "#4798B4" : "#304258"
                        RowLayout {
                            anchors { fill: parent; leftMargin: 13; rightMargin: 8; topMargin: 5; bottomMargin: 5 }
                            spacing: 8
                            Controls.TextArea {
                                id: prompt
                                objectName: "homeTextComposer"
                                Layout.fillWidth: true; Layout.fillHeight: true
                                enabled: root.s !== "initializing"
                                onTextChanged: root.draftEdited(text)
                                function useStarter(value) {
                                    forceActiveFocus()
                                    text = value
                                    cursorPosition = length
                                }
                                placeholderText: "Message Nina…"
                                placeholderTextColor: "#9EAAC2"
                                color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 14
                                textFormat: TextEdit.PlainText
                                padding: 4
                                wrapMode: TextEdit.Wrap
                                background: null
                                selectByMouse: true
                                function submit() {
                                    const message = text.trim()
                                    if (!root.readyForText || message.length === 0) return
                                    text = ""
                                    root.draftEdited("")
                                    Assistant.submitText(message)
                                    forceActiveFocus()
                                }
                                Keys.priority: Keys.BeforeItem
                                Keys.onPressed: function (event) {
                                    if (event.key !== Qt.Key_Return && event.key !== Qt.Key_Enter) {
                                        event.accepted = false
                                        return
                                    }
                                    if (event.modifiers & Qt.ShiftModifier) {
                                        event.accepted = false
                                        return
                                    }
                                    event.accepted = true
                                    submit()
                                }
                                Accessible.name: "Message to Nina"
                            }
                            ConsoleButton {
                                visible: !root.voiceUnavailable
                                text: root.s === "listening" ? "Send voice" : root.preview ? "Try voice" : "Talk"
                                enabled: (root.s === "idle" && !Assistant.muted) || root.s === "listening"
                                Accessible.name: root.s === "listening" ? "Finish voice message" : root.preview ? "Try the voice preview" : "Start talking"
                                Controls.ToolTip.visible: hovered && root.preview
                                Controls.ToolTip.text: "Try the voice controls in demo mode."
                                onClicked: Assistant.toggleMicrophone()
                            }
                            ConsoleButton {
                                primary: true; text: "Send"
                                enabled: root.readyForText && prompt.text.trim().length > 0
                                onClicked: prompt.submit()
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 9
                        Icon { name: root.voiceUnavailable ? "micoff" : "mic"; size: 13; color: "#91A0BB" }
                        Text {
                            Layout.fillWidth: true; elide: Text.ElideRight
                            text: root.preview ? "Preview does not call a model"
                                : root.voiceUnavailable ? "Voice not configured" : Assistant.muted ? "Microphone muted" : "Voice available"
                            color: "#A5B2C9"; font.family: Theme.fontUi; font.pixelSize: 11
                        }
                        ConsoleButton {
                            visible: !root.preview && root.voiceUnavailable
                            text: "Voice settings"
                            implicitHeight: 27
                            onClicked: root.openVoiceSettings()
                        }
                        ConsoleButton {
                            visible: !root.preview && !root.voiceUnavailable && Assistant.muted
                            text: "Unmute"
                            implicitHeight: 27
                            onClicked: Assistant.toggleMute()
                        }
                        Text {
                            visible: root.width >= 600 && Settings.values["general.showShortcutHints"]
                            text: "Enter to send · Shift+Enter for a new line"
                            color: "#A5B2C9"; font.family: Theme.fontUi; font.pixelSize: 11
                        }
                    }
                }
            }
        }
    }

}
