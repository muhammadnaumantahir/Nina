import QtQuick
import QtQuick.Layouts

// Home: Nina's primary, voice-first screen (design spec, screens 01–04).
Item {
    id: root
    readonly property string s: Assistant.state
    readonly property bool tight: stage.height < 400
    function focusInput() { idleInput.focusInput() }

    AmbientWash {
        anchors.fill: parent
        tint: (s === "thinking" || s === "speaking") ? Theme.violet : Theme.cyan
        strength: s === "listening" ? 0.14 : (s === "idle" ? 0.10 : 0.12)
    }

    RibbonField {
        id: viz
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
                        : "Press the microphone and speak naturally, or type below.\nI’m ready whenever you are."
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
                    Badge { text: "● Voice ready"; ok: true }
                    Badge { text: "English (US)" }
                    Badge { text: "Voice · Aria" }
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
                    Text { text: "Aria"; color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13 }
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
                            out.push("<font color='" + c + "'>" + w[i] + "</font>")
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
}
