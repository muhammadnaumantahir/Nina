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
    readonly property bool localRoute: Settings.currentProvider.provider_type === "local"
    readonly property bool cloudAllowed: !!Settings.values["ai.cloudApproved"]
    readonly property string model: Settings.values["ai.model"] || ""
    readonly property string routeTitle: preview ? "Demo preview"
        : (localRoute ? "On device" : Settings.currentProvider.display_name || "API provider")
    readonly property string routeDetail: preview ? "Sample replies · no model connected"
        : Settings.currentProvider.credential_required && !Settings.hasApiKey ? "Add your API key"
        : !localRoute && !cloudAllowed ? "Cloud requests are off"
        : model || ((providerId === "google_gemini" || (providerId === "cloud_auto" || providerId === "freellmapi")) ? "Auto model selection" : "Choose a model to start")
    readonly property bool compactWorkspace: width < 850 || height < 660
    readonly property bool readyForText: s === "idle" || s === "error" || s === "speaking"
    readonly property string coreStatus: s === "listening" ? (preview ? "Demo listening" : "Listening")
        : s === "thinking" ? "Thinking"
        : s === "speaking" ? (Assistant.paused ? "Playback paused" : preview ? "Demo speaking" : "Speaking")
        : s === "error" ? "Needs attention" : s === "initializing" ? "Starting"
        : preview ? "Demo standby" : voiceUnavailable ? "Text mode" : Assistant.muted ? "Mic muted" : "Standby"
    readonly property color coreColor: s === "thinking" ? "#FFCA83" : s === "speaking" ? "#A0C4FF"
        : s === "error" ? "#FF8C83" : "#78E7FA"
    readonly property bool voiceActionAvailable: !voiceUnavailable
        && ((s === "idle" && !Assistant.muted) || s === "listening" || ((s === "speaking" || (s === "thinking" && Assistant.speechInputAvailable)) && !Assistant.muted))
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
        tint: root.coreColor
        strength: 0.09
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
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 0
                radius: 23
                color: "#0A111D"
                border.color: "#263A4C"
                gradient: Gradient {
                    GradientStop { position: 0; color: "#0D1927" }
                    GradientStop { position: 0.58; color: "#0A1320" }
                    GradientStop { position: 1; color: "#0B111D" }
                }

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
                        spacing: 10
                        Rectangle {
                            Layout.preferredWidth: 33; Layout.preferredHeight: 33
                            radius: 10
                            color: "#122635"; border.color: "#294C5E"
                            Logo { anchors.centerIn: parent; size: 20 }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Label { color: "#8CA6BF"; text: "Nina / Command interface" }
                            Text {
                                Layout.fillWidth: true
                                text: Conversations.currentId < 0 ? "New conversation" : Conversations.currentTitle
                                textFormat: Text.PlainText
                                color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 13
                                font.weight: Font.DemiBold; elide: Text.ElideRight
                            }
                        }
                        Rectangle {
                            implicitWidth: stateGroup.implicitWidth + 20
                            implicitHeight: 29
                            radius: 8
                            color: Qt.rgba(root.coreColor.r, root.coreColor.g, root.coreColor.b, 0.075)
                            border.color: Qt.rgba(root.coreColor.r, root.coreColor.g, root.coreColor.b, 0.24)
                            RowLayout {
                                id: stateGroup
                                anchors.centerIn: parent
                                spacing: 7
                                Rectangle { width: 6; height: 6; radius: 3; color: root.coreColor }
                                Label {
                                    objectName: "ninaCoreState"
                                    text: root.coreStatus
                                    color: root.coreColor
                                }
                            }
                        }
                        ConsoleButton {
                            text: "+ New chat"
                            enabled: root.s === "idle" || root.s === "error"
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
                            id: commandStage
                            visible: textTranscript.count === 0
                            anchors.centerIn: parent
                            width: Math.max(0, Math.min(parent.width - 28, 785))
                            spacing: textTranscript.height < 355 ? 3 : 8

                            CoreOrb {
                                objectName: "ninaCommandCore"
                                Layout.fillWidth: true
                                Layout.preferredHeight: Math.min(290, Math.max(110, textTranscript.height - 143))
                                phase: root.s
                                level: Assistant.level
                                paused: Assistant.paused
                                muted: Assistant.muted
                                reduceMotion: Settings.values["general.reduceMotion"]
                            }
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                text: root.s === "listening" ? "I’m listening." : "At your command."
                                color: "#EAF8FF"; font.family: Theme.fontDisplay
                                font.pixelSize: textTranscript.height < 355 ? 29 : 44
                                font.weight: Font.Medium; font.letterSpacing: -0.8
                            }
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                text: root.s === "listening" ? "Finish when you’re ready."
                                    : root.preview ? "Try a voice demo or type below. Replies are samples."
                                    : root.voiceUnavailable ? "Type below to talk with Nina. Voice can be set up later."
                                    : "Talk to Nina or type a message below."
                                color: "#AABBD0"; font.family: Theme.fontUi; font.pixelSize: 13
                            }
                            RowLayout {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.topMargin: 5
                                spacing: 9
                                ConsoleButton {
                                    objectName: "ninaCoreAction"
                                    visible: !root.voiceUnavailable && !Assistant.muted
                                    enabled: root.voiceActionAvailable
                                    primary: true
                                    text: root.s === "listening" ? "Finish voice" : root.preview ? "Try voice demo" : "Talk to Nina"
                                    onClicked: Assistant.toggleMicrophone()
                                }
                                ConsoleButton {
                                    visible: root.voiceUnavailable
                                    text: "Set up voice"
                                    onClicked: root.openVoiceSettings()
                                }
                                ConsoleButton {
                                    enabled: root.s !== "initializing"
                                    text: "Type a message"
                                    onClicked: root.focusInput()
                                }
                            }
                        }
                    }

                    RowLayout {
                        visible: root.s === "thinking" || root.s === "error" || root.s === "listening" || root.s === "speaking"
                        Layout.fillWidth: true
                        spacing: 10
                        Row {
                            visible: root.s === "listening" || root.s === "speaking"
                            spacing: 3
                            Repeater {
                                model: 5
                                Rectangle {
                                    width: 2; radius: 1
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: root.coreColor
                                    height: 3 + (Assistant.paused ? 0 : Assistant.level * (16 - Math.abs(index - 2) * 5))
                                }
                            }
                            Layout.preferredHeight: 19
                        }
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
                                visible: !root.voiceUnavailable && textTranscript.count > 0
                                text: root.s === "listening" ? "Finish voice" : (root.s === "speaking" || root.s === "thinking") ? "Interrupt" : root.preview ? "Try voice" : "Talk"
                                enabled: root.voiceActionAvailable
                                Accessible.name: root.s === "listening" ? "Finish voice message"
                                    : (root.s === "speaking" || root.s === "thinking") ? "Interrupt and talk" : root.preview ? "Try the voice preview" : "Start talking"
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
                            text: Wake.message || (Wake.awaitingReply ? "Listening for your follow-up" : Wake.active ? (root.s === "idle" ? "Listening for Hey Nina" : (root.s === "speaking" || root.s === "thinking") ? "Say Hey Nina to interrupt" : "Wake paused") :
                                root.preview ? "Preview does not call a model"
                                : root.voiceUnavailable ? "Voice not configured" : Assistant.muted ? "Microphone muted" : "Voice available")
                            color: "#A5B2C9"; font.family: Theme.fontUi; font.pixelSize: 11
                        }
                        ConsoleButton {
                            visible: root.localRoute && !!root.model && Assistant.speechInputAvailable && !Assistant.muted
                            text: Wake.active ? "Stop wake mic" : "Enable Hey Nina"
                            implicitHeight: 27
                            onClicked: Wake.setActive(!Wake.active)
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
                            visible: root.width >= 780 && Settings.values["general.showShortcutHints"]
                            text: root.voiceUnavailable ? "Enter to send · Shift+Enter for a new line"
                                : "Space for voice · Enter to send · Shift+Enter for a new line"
                            color: "#A5B2C9"; font.family: Theme.fontUi; font.pixelSize: 11
                        }
                    }
                }
            }
        }
    }

}
