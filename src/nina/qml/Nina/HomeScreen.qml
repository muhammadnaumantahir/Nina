import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// Home: Nina's primary, voice-first screen (design spec, screens 01–04).
Item {
    id: root
    readonly property string s: Assistant.state
    readonly property bool tight: stage.height < 400
    readonly property bool voiceUnavailable: typeof Assistant.voicePreviewOnly === "undefined" || Assistant.voicePreviewOnly
    readonly property string providerId: Settings.values["ai.providerId"] || ""
    readonly property bool liveWorkspace: (providerId !== "" && providerId !== "demo")
                                          || (typeof Assistant.voicePreviewOnly !== "undefined" && Assistant.voicePreviewOnly)
    readonly property bool compactWorkspace: width < 850 || height < 660
    function focusInput() {
        if (liveWorkspace) prompt.forceActiveFocus()
        else idleInput.focusInput()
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

    RibbonField {
        id: viz
        visible: !root.liveWorkspace
        anchors { top: parent.top; topMargin: 16; left: parent.left; right: parent.right }
        height: Math.max(220, Math.min(520, root.height * 0.40))
        vizState: root.s
        level: Assistant.level
        muted: Assistant.muted
        reduceMotion: Settings.values["general.reduceMotion"]
    }

    component Panel: Item {
        property bool active: false
        anchors.fill: parent
        opacity: active ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { NumberAnimation { duration: Theme.durPanel; easing.type: Easing.InOutCubic } }
    }
    component Label: Text {
        color: Theme.t3
        font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.3
        font.capitalization: Font.AllUppercase
    }
    component Display: Text {
        color: Theme.t1
        font.family: Theme.fontDisplay; font.pixelSize: root.tight ? 36 : 46; font.weight: Font.Light
        font.letterSpacing: -0.6
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }

    Item {
        id: stage
        visible: !root.liveWorkspace
        anchors { top: viz.bottom; topMargin: -4; left: parent.left; right: parent.right; bottom: parent.bottom }

        // ---------------- idle / initializing / error ----------------
        Panel {
            active: root.s === "idle" || root.s === "initializing" || root.s === "error" || root.s === "disconnected"
            ColumnLayout {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top
                width: Math.min(parent.width - 80, 700)
                spacing: 0
                Label {
                    Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 14
                    color: root.s === "error" ? Theme.err : Theme.t3
                    text: root.s === "initializing" ? "Getting ready" : root.s === "error" ? "Something went wrong"
                        : (function () { var h = new Date().getHours(); return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening" })()
                }
                Display {
                    Layout.fillWidth: true
                    text: root.s === "initializing" ? "Waking up…" : root.s === "error" ? "I couldn’t do that." : "Hello, " + Assistant.userName + ". I’m Nina."
                }
                Text {
                    visible: !root.tight
                    Layout.fillWidth: true; Layout.topMargin: 14
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 16; lineHeight: 1.45
                    text: root.s === "error" ? Assistant.errorMessage
                        : root.s === "initializing" ? "Checking your audio devices."
                        : "Try the voice controls or type below. This preview uses sample responses."
                }
                RowLayout {
                    visible: root.s === "idle" && !root.tight
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 18
                    spacing: 10
                    component Badge: Rectangle {
                        property string text: ""
                        property bool ok: false
                        implicitHeight: 24; implicitWidth: bt.implicitWidth + 22; radius: 12
                        color: ok ? Qt.rgba(0.24, 0.86, 0.59, 0.10) : Qt.rgba(1, 1, 1, 0.05)
                        Text { id: bt; anchors.centerIn: parent; text: parent.text; color: parent.ok ? Theme.ok : Theme.t2
                               font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
                    }
                    Badge { text: "Voice preview" }
                    Badge { text: "Sample responses" }
                }
                MicButton {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 14 : 26
                    size: root.tight ? 68 : 88
                    kind: root.s === "error" ? "error" : (root.s === "initializing" ? "muted" : "idle")
                    caption: root.s === "error" ? "Dismiss" : "Click to talk"
                    accessibleName: "Start talking"
                    enabled: root.s !== "initializing"
                    onClicked: root.s === "error" ? Assistant.dismissError() : Assistant.toggleMicrophone()
                }
                PillInput {
                    id: idleInput
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 14
                    Layout.preferredWidth: Math.min(680, parent.width)
                    enabledInput: root.s === "idle"
                    onSubmitted: function (text) { Assistant.submitText(text) }
                }
                RowLayout {
                    visible: !root.tight && Settings.values["general.showShortcutHints"]
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 18
                    spacing: 22
                    component Hint: RowLayout {
                        property string key: ""
                        property string key2: ""
                        property string label: ""
                        spacing: 8
                        KeyCap { text: parent.key }
                        KeyCap { visible: parent.key2 !== ""; text: parent.key2 }
                        Text { text: parent.label; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13 }
                    }
                    Hint { key: "Space"; label: "talk" }
                    Hint { key: "Esc"; label: "stop" }
                    Hint { key: "Ctrl"; key2: "K"; label: "type" }
                }
            }
        }

        // ---------------- listening ----------------
        Panel {
            active: root.s === "listening"
            ColumnLayout {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top
                width: Math.min(parent.width - 80, 780)
                spacing: 0
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 14
                    spacing: 14
                    Rectangle { width: 8; height: 8; radius: 4; color: Assistant.muted ? Theme.warn : Theme.cyan }
                    Label { color: Assistant.muted ? Theme.warn : Theme.cyan; text: Assistant.muted ? "Muted" : "Listening" }
                    Text { text: "·"; color: Theme.t4 }
                    Text { text: Assistant.elapsedText; color: Theme.t2; font.family: Theme.fontDisplay; font.pixelSize: 15; font.letterSpacing: 0.6 }
                }
                Display { Layout.fillWidth: true; text: Assistant.muted ? "Microphone muted." : "I’m listening." }
                Text {
                    visible: !root.tight
                    Layout.fillWidth: true; Layout.topMargin: 16; Layout.preferredHeight: 66
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; elide: Text.ElideRight; maximumLineCount: 2
                    color: Theme.t2; font.family: Theme.fontDisplay; font.pixelSize: 21; font.weight: Font.Light; lineHeight: 1.4
                    text: Assistant.partialText + (Assistant.partialText !== "" ? " ▏" : "")
                }
                Waveform {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 8 : 12
                    Layout.preferredWidth: 520; Layout.preferredHeight: 48
                    mode: "live"; level: Assistant.muted ? 0 : Assistant.level
                    running: root.s === "listening"
                }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 10 : 22
                    spacing: 44
                    RoundButton { icon: Assistant.muted ? "mic" : "micoff"; caption: Assistant.muted ? "Unmute" : "Mute"; active: Assistant.muted; onClicked: Assistant.toggleMute() }
                    MicButton { kind: "listening"; size: root.tight ? 68 : 88; caption: "Stop & send"; accessibleName: "Stop listening and send"; onClicked: Assistant.stopAndSend() }
                    RoundButton { icon: "x"; caption: "Cancel"; onClicked: Assistant.cancel() }
                }
            }
        }

        // ---------------- thinking ----------------
        Panel {
            active: root.s === "thinking"
            ColumnLayout {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top
                width: Math.min(parent.width - 80, 820)
                spacing: 0
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 14
                    spacing: 12
                    Label { color: Theme.violet; text: "Thinking" }
                    Row {
                        spacing: 5
                        Repeater {
                            model: 3
                            Rectangle {
                                width: 6; height: 6; radius: 3; color: Theme.violet
                                SequentialAnimation on opacity {
                                    running: root.s === "thinking"; loops: Animation.Infinite
                                    PauseAnimation { duration: index * 180 }
                                    NumberAnimation { from: 0.25; to: 1; duration: 420 }
                                    NumberAnimation { from: 1; to: 0.25; duration: 420 }
                                    PauseAnimation { duration: (2 - index) * 180 }
                                }
                            }
                        }
                    }
                }
                Display { Layout.fillWidth: true; text: "Let me think that through." }
                Rectangle {
                    visible: !root.tight
                    Layout.fillWidth: true; Layout.topMargin: 24
                    implicitHeight: said.implicitHeight + 52
                    radius: Theme.radiusCard; color: Qt.rgba(0.086, 0.114, 0.165, 0.85); border.color: Theme.line1
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 24; spacing: 10
                        Label { text: "You said" }
                        Text {
                            id: said
                            Layout.fillWidth: true; wrapMode: Text.WordWrap
                            text: "“" + Assistant.userText + "”"
                            color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 21; font.weight: Font.Light; lineHeight: 1.4
                        }
                    }
                }
                Item {  // refined indeterminate progress — no percentages
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 24
                    Layout.preferredWidth: 520; Layout.preferredHeight: 3
                    Rectangle { anchors.fill: parent; radius: 1.5; color: Theme.s3 }
                    Item {
                        anchors.fill: parent; clip: true
                        Rectangle {
                            id: sweep
                            width: 180; height: 3; radius: 1.5
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "transparent" }
                                GradientStop { position: 0.5; color: Theme.violet }
                                GradientStop { position: 1; color: "transparent" }
                            }
                            SequentialAnimation on x {
                                running: root.s === "thinking"; loops: Animation.Infinite
                                NumberAnimation { from: -180; to: 520; duration: 1900; easing.type: Easing.InOutCubic }
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 14
                    Layout.preferredWidth: 520
                    Text { text: "✓  Heard you"; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Medium }
                    Item { Layout.fillWidth: true }
                    Text { text: "●  Understanding"; color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Medium }
                    Item { Layout.fillWidth: true }
                    Text { text: "Composing a reply"; color: Theme.t4; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Medium }
                }
                AppButton {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 12 : 26
                    text: "Cancel request"; icon: "x"; color: "transparent"
                    onClicked: Assistant.cancel()
                }
            }
        }

        // ---------------- speaking ----------------
        Panel {
            active: root.s === "speaking"
            ColumnLayout {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.top
                width: Math.min(parent.width - 80, 1180)
                spacing: 0
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 16
                    spacing: 14
                    Row {
                        spacing: 3
                        Repeater {
                            model: 5
                            Rectangle {
                                width: 3; radius: 1.5; anchors.verticalCenter: parent.verticalCenter
                                color: index % 2 ? Theme.violet : Theme.cyan
                                height: 6 + 10 * Math.abs(Math.sin(Assistant.level * 6 + index * 1.3))
                            }
                        }
                    }
                    Label { color: Theme.violet; text: "Speaking" }
                    Text { text: "·"; color: Theme.t4 }
                    Text { text: "Voice preview"; color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13 }
                }
                Text {
                    id: transcript
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    textFormat: Text.StyledText
                    font.family: Theme.fontDisplay; font.pixelSize: root.tight ? 21 : 27; font.weight: Font.Light; lineHeight: 1.4
                    color: Theme.t4
                    text: {
                        var w = Assistant.replyText.split(" "), out = []
                        for (var i = 0; i < w.length; i++) {
                            var c = i < Assistant.spokenWords ? "#F2F5FA" : (i === Assistant.spokenWords ? "#2FE0F5" : "#475268")
                            const word = w[i].replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
                            out.push("<font color='" + c + "'>" + word + "</font>")
                        }
                        return out.join(" ")
                    }
                }
                Waveform {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 10 : 22
                    Layout.preferredWidth: 520; Layout.preferredHeight: 40
                    mode: "playback"; progress: Assistant.progress; accent: Theme.cyan; accent2: Theme.violet
                }
                Text {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6
                    text: Assistant.spokenWords + " / " + Assistant.totalWords + " words"
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12
                }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter; Layout.topMargin: root.tight ? 8 : 16
                    spacing: 44
                    RoundButton { icon: Assistant.paused ? "play" : "pause"; caption: Assistant.paused ? "Resume" : "Pause"; onClicked: Assistant.togglePause() }
                    MicButton { kind: "speaking"; size: root.tight ? 68 : 88; caption: "Interrupt & talk"; accessibleName: "Interrupt Nina and talk"; onClicked: Assistant.interrupt() }
                    RoundButton { icon: "stop"; caption: "Stop"; onClicked: Assistant.stopSpeaking() }
                }
            }
        }
    }
    // Real-provider workspace. The voice preview remains a separate, explicitly labelled mode.
    Item {
        id: textWorkspace
        objectName: "homeTextWorkspace"
        visible: root.liveWorkspace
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
                Layout.preferredHeight: root.compactWorkspace ? 92 : 128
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
                    Label { color: "#A6D8ED"; text: "Nina / Assistant workspace" }
                    Text {
                        Layout.fillWidth: true
                        text: "A little space to think."
                        color: Theme.t1; font.family: Theme.fontDisplay
                        font.pixelSize: root.compactWorkspace ? 26 : 36
                        font.weight: Font.DemiBold; font.letterSpacing: -0.7
                        elide: Text.ElideRight
                    }
                    Text {
                        visible: !root.compactWorkspace
                        text: "Write, plan, and explore in a focused conversation."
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
                        Rectangle {
                            visible: root.width >= 600
                            Layout.preferredWidth: routeLabel.implicitWidth + 19
                            Layout.preferredHeight: 26
                            color: "#1A2435"; border.color: "#2C3B52"; radius: 13
                            Text {
                                id: routeLabel
                                anchors.centerIn: parent
                                text: root.providerId === "ollama" ? "Local • Ollama" : root.providerId ? "API provider" : "Provider setup"
                                color: "#AACAE8"; font.family: Theme.fontUi; font.pixelSize: 11
                                font.weight: Font.DemiBold
                            }
                        }
                        ConsoleButton {
                            text: root.width < 600 ? "+" : "+  New chat"
                            enabled: root.s === "idle" || root.s === "error"
                            Accessible.name: "New chat"
                            onClicked: {
                                Conversations.newConversation()
                                if (root.s === "error") Assistant.dismissError()
                                prompt.text = ""
                                prompt.forceActiveFocus()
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
                        delegate: Item {
                            width: ListView.view.width - 8
                            implicitHeight: messageCard.height
                            readonly property bool mine: model.sender === "user"

                            Rectangle {
                                id: messageCard
                                anchors { top: parent.top; right: parent.mine ? parent.right : undefined
                                          left: parent.mine ? undefined : parent.left }
                                width: Math.min(parent.width, Math.max(180, parent.width * 0.82))
                                height: messageContent.implicitHeight + 20
                                radius: 13
                                color: parent.mine ? "#192C3A" : "#172131"
                                border.color: parent.mine ? "#2C505E" : "#29374C"
                                ColumnLayout {
                                    id: messageContent
                                    anchors { top: parent.top; left: parent.left; right: parent.right; margins: 10 }
                                    spacing: 4
                                    Label {
                                        color: model.sender === "user" ? "#84DCEA" : "#C1B6FC"
                                        text: model.sender === "user" ? "You" : "Nina"
                                    }
                                    TextEdit {
                                        Layout.fillWidth: true
                                        readOnly: true; selectByMouse: true
                                        textFormat: TextEdit.PlainText; wrapMode: TextEdit.Wrap
                                        text: model.text
                                        color: Theme.t1; selectionColor: "#355A79"
                                        font.family: Theme.fontUi; font.pixelSize: 14
                                        Accessible.role: Accessible.StaticText
                                        Accessible.name: (model.sender === "user" ? "You: " : "Nina: ") + model.text
                                    }
                                }
                            }
                        }

                        ColumnLayout {
                            visible: textTranscript.count === 0
                            anchors.centerIn: parent
                            width: Math.max(0, Math.min(parent.width - 14, 520))
                            spacing: 9
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                text: "What’s on your mind?"
                                color: Theme.t1; font.family: Theme.fontDisplay
                                font.pixelSize: root.compactWorkspace ? 23 : 29
                            }
                            Text {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                                text: "Ask a question or start with an idea."
                                color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
                            }
                            RowLayout {
                                visible: root.width >= 570 && textTranscript.height >= 145
                                Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 3
                                spacing: 7
                                ConsoleButton {
                                    text: "Plan my week"
                                    onClicked: { prompt.text = "Help me plan my week."; prompt.forceActiveFocus() }
                                }
                                ConsoleButton {
                                    text: "Explain a concept"
                                    onClicked: { prompt.text = "Help me understand "; prompt.forceActiveFocus() }
                                }
                                ConsoleButton {
                                    text: "Draft a message"
                                    onClicked: { prompt.text = "Help me write a message to "; prompt.forceActiveFocus() }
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
                            text: root.s === "error" ? Assistant.errorMessage : Assistant.partialText || "Listening…"
                            textFormat: Text.PlainText
                            color: root.s === "error" ? "#FFA7AF" : "#8CE7F4"; font.family: Theme.fontUi; font.pixelSize: 12
                            wrapMode: Text.WordWrap; elide: Text.ElideRight; maximumLineCount: 2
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
                                enabled: root.s === "idle" || root.s === "error"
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
                                    if (!enabled || message.length === 0) return
                                    text = ""
                                    Assistant.submitText(message)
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
                                text: root.s === "listening" ? "Send voice" : "Talk"
                                enabled: root.s === "idle" || root.s === "listening"
                                Accessible.name: root.s === "listening" ? "Finish voice message" : "Start talking"
                                onClicked: Assistant.toggleMicrophone()
                            }
                            ConsoleButton {
                                primary: true; text: "Send"
                                enabled: prompt.enabled && prompt.text.trim().length > 0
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
                            text: root.voiceUnavailable ? "Text chat • Voice not connected" : "Text and voice input"
                            color: "#A5B2C9"; font.family: Theme.fontUi; font.pixelSize: 11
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
