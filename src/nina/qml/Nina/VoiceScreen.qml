import QtQuick
import QtQuick.Layouts

Item {
    id: voice
    objectName: "voiceScreen"
    Component.onDestruction: { if (Assistant && Assistant.state === "listening") Assistant.cancel() }
    signal back()
    signal setup()
    readonly property string mode: Assistant.state
    readonly property bool busy: ["speaking","thinking","listening"].includes(mode)
    property bool transcript: true
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 26
        spacing: 16
        RowLayout {
            AppButton { text: "Back to chat"; outline: true; onClicked: voice.back() }
            Item { Layout.fillWidth: true }
            AppButton { text: "Voice settings"; icon: "settings"; outline: true; onClicked: voice.setup() }
        }
        Item { Layout.fillWidth: true; Layout.fillHeight: true
            PulseOrb { anchors.centerIn: parent; width: Math.min(parent.height,parent.width,440); height: width; instrument: true }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            font.family: Theme.fontDisplay; font.pixelSize: 29; color: Theme.cyan
            text: voice.mode === "error" ? "Voice unavailable" : Assistant.paused ? "Paused" :
                voice.busy ? voice.mode.charAt(0).toUpperCase()+voice.mode.slice(1)+"…" :
                Assistant.muted ? "Microphone muted" : "Talk to Nina"
        }
        Text {
            Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight
            font.family: Theme.fontUi; font.pixelSize: 17; color: Theme.t2
            text: voice.mode==="error" ? Assistant.errorMessage : Assistant.voicePreviewOnly ? "Set up voice input in Voice settings." :
                voice.mode==="listening" ? (voice.transcript && Assistant.partialText || Assistant.elapsedText) :
                voice.busy ? "Open chat for the full conversation." : "Start the microphone when you’re ready."
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 28; spacing: 12
            AppButton { icon: Assistant.muted ? "micoff" : "mic"; text: Assistant.muted ? "Unmute" : "Mute"; onClicked: Assistant.toggleMute() }
            AppButton {
                objectName: "voiceAction"
                primary: true
                text: voice.mode==="listening" ? "Finish" : voice.mode==="speaking" ? (Assistant.paused ? "Resume" : "Pause") :
                    voice.mode==="error" ? "Dismiss" : "Start talking"
                enabled: voice.mode==="error" || voice.mode==="speaking" || voice.mode==="listening" ||
                    (voice.mode==="idle" && !Assistant.voicePreviewOnly && !Assistant.muted)
                onClicked: {
                    if (voice.mode==="error") Assistant.dismissError()
                    else if (voice.mode==="speaking") Assistant.togglePause()
                    else Assistant.toggleMicrophone()
                }
            }
            AppButton { visible: voice.busy; danger: true; icon: "stop"; text: "Stop"
                onClicked: voice.mode==="speaking" ? Assistant.stopSpeaking() : Assistant.cancel() }
            AppButton { outline: true; text: voice.transcript ? "Hide captions" : "Show captions"; onClicked: voice.transcript=!voice.transcript }
        }
    }
}
