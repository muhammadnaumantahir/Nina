import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

// The chat: title, transcript and composer.
Item {
    id: root
    readonly property string s: Assistant.state
    readonly property bool voiceUnavailable: Assistant.voicePreviewOnly
    readonly property string providerId: Settings.values["ai.providerId"] || ""
    readonly property bool preview: providerId === ""
    readonly property bool localRoute: Settings.currentProvider.provider_type === "local"
    readonly property bool cloudAllowed: !!Settings.values["ai.cloudApproved"]
    readonly property string model: Settings.values["ai.model"] || ""
    readonly property string providerName: Settings.currentProvider.display_name || "API provider"
    readonly property string routeDetail: Settings.currentProvider.credential_required && !Settings.hasApiKey ? "Add your API key"
        : !localRoute && !cloudAllowed ? "Cloud requests are off"
        : model || ((providerId === "google_gemini" || providerId === "cloud_auto" || providerId === "freellmapi") ? "Auto" : "Choose a model")
    readonly property bool readyForText: s === "idle" || s === "error" || s === "speaking"
    readonly property string coreStatus: s === "listening" ? (preview ? "Demo listening" : "Listening")
        : s === "thinking" ? "Thinking"
        : s === "speaking" ? (Assistant.paused ? "Playback paused" : preview ? "Demo speaking" : "Speaking")
        : s === "error" ? "Needs attention" : s === "initializing" ? "Starting" : ""
    readonly property color coreColor: s === "error" ? "#FF8C83" : Theme.cyan
    readonly property bool voiceActionAvailable: !voiceUnavailable
        && ((s === "idle" && !Assistant.muted) || s === "listening" || ((s === "speaking" || (s === "thinking" && Assistant.speechInputAvailable)) && !Assistant.muted))
    property string initialDraft: ""
    property bool renaming: false
    property bool confirmingDelete: false
    signal draftEdited(string value)
    signal inspect()
    signal openModelSetup()
    signal openVoiceSettings()
    function focusInput() { prompt.forceActiveFocus() }
    function clearDraft() { prompt.text = ""; root.draftEdited(""); Attachment.clear(); renaming = false; confirmingDelete = false }
    function resetDraft() { clearDraft(); focusInput() }
    function startNewChat() {
        if (!readyForText) return
        Conversations.newConversation()
        if (s === "error") Assistant.dismissError()
        resetDraft()
    }
    Component.onCompleted: { prompt.text = initialDraft; Qt.callLater(transcript.positionViewAtEnd) }

    component LinkButton: Controls.Button {
        id: link
        leftPadding: 8; rightPadding: 8; topPadding: 4; bottomPadding: 4
        focusPolicy: Qt.StrongFocus
        font.family: Theme.fontUi; font.pixelSize: 12
        Accessible.name: text
        contentItem: Text {
            text: link.text; font: link.font; textFormat: Text.PlainText; elide: Text.ElideRight
            color: link.hovered || link.visualFocus ? Theme.t1 : Theme.t3
        }
        background: Rectangle {
            radius: 8
            color: link.hovered ? Theme.s2 : "transparent"
            border.color: link.visualFocus ? Theme.cyan : "transparent"
        }
    }

    Dialogs.FileDialog {
        id: attachPicker
        title: "Attach a PDF or text file"
        nameFilters: ["PDF and text (*.pdf *.txt *.md *.csv *.py)"]
        onAccepted: { Attachment.load(selectedFile); root.focusInput() }
    }

    Item {
        objectName: "homeTextWorkspace"
        anchors.fill: parent

        ColumnLayout {
            anchors {
                top: parent.top; bottom: parent.bottom; topMargin: Theme.pageTop; bottomMargin: 27
                horizontalCenter: parent.horizontalCenter
            }
            width: Math.max(0, Math.min(parent.width - (parent.width < 850 ? 32 : 112), 960))
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                // Rename and Delete stay out of the way until the header is hovered or focused.
                HoverHandler { id: header }
                Text {
                    visible: !root.renaming
                    Layout.maximumWidth: root.width * 0.45
                    text: Conversations.currentId < 0 ? "New chat" : Conversations.currentTitle
                    textFormat: Text.PlainText; elide: Text.ElideRight
                    color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 22; font.weight: Font.DemiBold
                }
                TextBox {
                    id: titleField
                    visible: root.renaming
                    Layout.preferredWidth: 320
                    accessibleName: "Conversation title"
                    function save() {
                        if (text.trim()) Conversations.rename(Conversations.currentId, text.trim())
                        root.renaming = false
                    }
                }
                LinkButton {
                    opacity: root.renaming || header.hovered || activeFocus ? 1 : 0
                    visible: Conversations.currentId >= 0 && !root.confirmingDelete
                    text: root.renaming ? "Save" : "Rename"
                    onClicked: {
                        if (root.renaming) titleField.save()
                        else { titleField.text = Conversations.currentTitle; root.renaming = true }
                    }
                }
                LinkButton {
                    visible: Conversations.currentId >= 0 && !root.renaming && !root.confirmingDelete
                    text: "Delete"
                    opacity: header.hovered || activeFocus ? 1 : 0
                    onClicked: root.confirmingDelete = true
                }
                LinkButton { visible: root.renaming || root.confirmingDelete; text: "Cancel"; onClicked: { root.renaming = false; root.confirmingDelete = false } }
                AppButton {
                    visible: root.confirmingDelete; danger: true; text: "Delete this chat"; implicitHeight: 32
                    onClicked: { root.confirmingDelete = false; Conversations.remove(Conversations.currentId) }
                }
                Item { Layout.fillWidth: true }
                LinkButton {
                    objectName: "homeModelSetup"
                    font.pixelSize: 13
                    rightPadding: 0
                    Layout.maximumWidth: 320
                    text: root.preview ? "Set up AI" : root.providerName + " · " + root.routeDetail
                    Accessible.name: "Model settings"
                    onClicked: root.openModelSetup()
                }
            }

            Text {
                Layout.fillWidth: true
                visible: root.s === "thinking" && text.length > 0
                text: (Assistant.streamText || "").slice(-500)
                color: Theme.t1
                font.family: Theme.fontUi
                font.pixelSize: 16
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                maximumLineCount: 6
            }
            ListView {
                id: transcript
                objectName: "homeTextTranscript"
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.minimumHeight: 0
                model: Conversations.messages
                clip: true
                spacing: 20
                topMargin: 8; bottomMargin: 6
                boundsBehavior: Flickable.StopAtBounds
                Controls.ScrollBar.vertical: Controls.ScrollBar { policy: Controls.ScrollBar.AsNeeded }
                onCountChanged: Qt.callLater(transcript.positionViewAtEnd)
                delegate: MessageBubble {
                    width: ListView.view.width
                    maxWidth: Math.min(720, width * 0.86)
                    sender: model.sender
                    text: model.text
                    time: model.time
                }
                Column {
                    visible: transcript.count === 0
                    anchors.centerIn: parent
                    width: parent.width - 32
                    spacing: 13
                    PulseOrb {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: Math.min(280, Math.max(0, transcript.height - 162))
                        height: width
                        visible: width > 72
                    }
                    Text {
                        width: parent.width; horizontalAlignment: Text.AlignHCenter
                        textFormat: Text.PlainText; elide: Text.ElideRight
                        readonly property int hour: new Date().getHours()
                        text: (hour<12 ? "Good morning" : hour<18 ? "Good afternoon" : "Good evening") + (Assistant.userName ? ", " + Assistant.userName : "")
                        color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: root.width > 900 ? 40 : 32; font.weight: Font.DemiBold
                    }
                    Text {
                        width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                        text: root.preview ? "Demo preview: replies are samples until you set up AI."
                            : "What can I help you with?"
                        color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                visible: !transcript.count && root.s === "idle" && !prompt.text && !Attachment.name && root.height>500
                spacing: 10
                AppButton { text: "Quick actions"; outline: true; icon: "history"; onClicked: DesktopTools.route("desktop tools") }
                AppButton { text: "Inspect screen or file"; outline: true; icon: "square"; onClicked: root.inspect() }
                AppButton { text: "Check my PC"; outline: true; icon: "tools"; onClicked: DesktopTools.route("analyze performance") }
            }
            RowLayout {
                visible: root.coreStatus !== "" && root.s !== "initializing"
                Layout.fillWidth: true
                spacing: 10
                Row {
                    visible: root.s === "listening" || root.s === "speaking"
                    Layout.preferredHeight: 19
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
                }
                Text {
                    objectName: "ninaCoreState"
                    text: root.coreStatus
                    color: root.coreColor; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold
                }
                Text {
                    Layout.fillWidth: true
                    text: root.s === "error" ? Assistant.errorMessage
                        : root.s === "listening" ? (Assistant.partialText || Assistant.elapsedText) : ""
                    textFormat: Text.PlainText
                    color: root.s === "error" ? "#FFA7AF" : Theme.t2; font.family: Theme.fontUi; font.pixelSize: 12
                    wrapMode: Text.WordWrap; elide: Text.ElideRight; maximumLineCount: 2
                }
                LinkButton { visible: root.s === "speaking"; text: Assistant.paused ? "Resume" : "Pause"; onClicked: Assistant.togglePause() }
                LinkButton { visible: root.s === "error" && !root.preview; text: "Model settings"; onClicked: root.openModelSetup() }
                LinkButton {
                    text: root.s === "error" ? "Dismiss" : root.s === "speaking" ? "Stop" : "Cancel"
                    onClicked: {
                        if (root.s === "error") Assistant.dismissError()
                        else if (root.s === "speaking") Assistant.stopSpeaking()
                        else Assistant.cancel()
                    }
                }
            }

            RowLayout {
                visible: !!Attachment.name || !!Attachment.error
                Layout.fillWidth: true
                spacing: 8
                Text {
                    objectName: "attachmentNote"
                    Layout.fillWidth: true
                    textFormat: Text.PlainText; wrapMode: Text.Wrap
                    text: Attachment.error || (Attachment.name + (Attachment.note ? " · " + Attachment.note : "")
                        + (root.preview || root.localRoute ? "" : " · will be sent to " + root.providerName))
                    color: Attachment.error ? "#FFA7AF" : Theme.t2; font.family: Theme.fontUi; font.pixelSize: 12
                }
                LinkButton { text: "Remove"; onClicked: Attachment.clear() }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.max(80, Math.min(132, prompt.implicitHeight + 26))
                radius: 16
                color: Theme.s1
                border.color: prompt.activeFocus ? Qt.rgba(0.21, 0.81, 0.93, 0.9) : "#315975"
                RowLayout {
                    anchors { fill: parent; leftMargin: 12; rightMargin: 12; topMargin: 10; bottomMargin: 10 }
                    spacing: 14
                    AppButton {
                        objectName: "homeAttach"
                        text: "+ Attach"; implicitHeight: 44
                        onClicked: attachPicker.open()
                    }
                    Controls.ScrollView {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        Controls.TextArea {
                            id: prompt
                            objectName: "homeTextComposer"
                            enabled: root.s !== "initializing"
                            onTextChanged: root.draftEdited(text)
                            placeholderText: "Ask Nina anything…"
                            placeholderTextColor: Theme.t3
                            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 14
                            textFormat: TextEdit.PlainText
                            verticalAlignment: TextEdit.AlignVCenter
                            wrapMode: TextEdit.Wrap
                            background: null
                            selectByMouse: true
                            function submit() {
                                const message = text.trim()
                                const file = Attachment.name
                                if (!root.readyForText || (!message && !file)) return
                                text = ""
                                root.draftEdited("")
                                if (file) {
                                    const content = Attachment.text
                                    Attachment.clear()
                                    Assistant.submitAttachment(message, file, content)
                                } else Assistant.submitText(message)
                                forceActiveFocus()
                            }
                            Keys.priority: Keys.BeforeItem
                            Keys.onPressed: function (event) {
                                if ((event.key !== Qt.Key_Return && event.key !== Qt.Key_Enter)
                                        || (event.modifiers & Qt.ShiftModifier)) {
                                    event.accepted = false
                                    return
                                }
                                event.accepted = true
                                submit()
                            }
                            Accessible.name: "Message to Nina"
                        }
                    }
                    AppButton {
                        objectName: "ninaCoreAction"
                        icon: "mic"
                        implicitHeight: 44
                        enabled: root.voiceUnavailable || root.voiceActionAvailable
                        text: root.s === "listening" ? "Finish voice" : (root.s === "speaking" || root.s === "thinking") && !root.voiceUnavailable ? "Interrupt" : root.voiceUnavailable ? "Set up mic" : "Speak"
                        onClicked: root.voiceUnavailable ? root.openVoiceSettings() : Assistant.toggleMicrophone()
                    }
                    AppButton {
                        objectName: "homeSend"
                        primary: true; dimDisabled: false; text: "Send"; implicitHeight: 44
                        enabled: root.readyForText && (prompt.text.trim().length > 0 || !!Attachment.name)
                        onClicked: prompt.submit()
                    }
                }
            }

            RowLayout {
                readonly property string note: Wake.message || (Wake.awaitingReply ? "Listening for your follow-up"
                    : Wake.active ? (root.s === "idle" ? "Listening for Hey Nina" : (root.s === "speaking" || root.s === "thinking") ? "Say Hey Nina to interrupt" : "Wake paused")
                    : !root.voiceUnavailable && Assistant.muted ? "Microphone muted" : "")
                readonly property bool canWake: root.localRoute && !!root.model && Assistant.speechInputAvailable && !Assistant.muted
                visible: !!note || canWake
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true; elide: Text.ElideRight
                    text: parent.note
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12
                }
                LinkButton { visible: parent.canWake; text: Wake.active ? "Stop wake mic" : "Enable Hey Nina"; onClicked: Wake.setActive(!Wake.active) }
                LinkButton { visible: !root.voiceUnavailable && Assistant.muted; text: "Unmute"; onClicked: Assistant.toggleMute() }
            }
        }
    }
}
