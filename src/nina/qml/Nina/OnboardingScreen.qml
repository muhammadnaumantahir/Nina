import QtQuick
import QtQuick.Layouts

// First launch (design spec, screen 10): Welcome, Microphone, AI, Ready.
// Everything here can be skipped and changed later in Settings.
Item {
    id: root
    signal modelSetupRequested()
    property int step: 0
    readonly property int lastStep: 3
    readonly property real colWidth: Math.min(620, width - 80)
    readonly property var inputOptions: [{ label: "System default", value: "" }].concat(
        Devices.inputs.map(function (d) { return { label: d.name, value: d.id } }))
    readonly property var providerOptions: [{ label: "Decide later", value: "" }].concat(
        Settings.providers.map(function (p) { return { label: p.display_name, value: p.provider_id } }))
    readonly property var profileOptions: Settings.profiles.map(function (p) { return { label: p.display_name, value: p.profile_id } })

    function finish() { MicTest.stop(); Settings.set("general.onboardingDone", true) }
    function profileText(id) {
        for (var i = 0; i < Settings.profiles.length; i++)
            if (Settings.profiles[i].profile_id === id) return Settings.profiles[i].description
        return ""
    }
    onStepChanged: if (step !== 1) MicTest.stop()
    Component.onDestruction: MicTest.stop()

    component Headline: Text {
        width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
        color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 34; font.weight: Font.Light
    }
    component Lead: Text {
        width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; lineHeight: 1.45
        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 16
    }
    component Point: RowLayout {
        property string icon: ""
        property string title: ""
        property string body: ""
        width: parent.width
        spacing: 16
        Rectangle {
            Layout.alignment: Qt.AlignTop
            width: 40; height: 40; radius: 12; color: Theme.s2; border.color: Theme.line2
            Icon { anchors.centerIn: parent; name: parent.parent.icon; size: 18; color: Theme.cyan }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 3
            Text { text: title; color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.DemiBold }
            Text { Layout.fillWidth: true; text: body; wrapMode: Text.WordWrap; lineHeight: 1.35; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14 }
        }
    }

    // ------------------------------------------------------------- content
    Item {
        id: stage
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: footer.top; bottomMargin: 8 }

        // ---- 0 Welcome
        Column {
            visible: root.step === 0
            anchors.centerIn: parent
            width: root.colWidth
            spacing: 18
            RibbonField {
                width: parent.width; height: 170
                vizState: "idle"; level: 0
                running: root.step === 0
                reduceMotion: Settings.values["general.reduceMotion"]
            }
            Headline { text: "Meet Nina" }
            Lead { text: "Your desktop assistant. Type a message or talk to Nina." }
            Item { width: 1; height: 4 }
            Point { icon: "mic"; title: "Start with chat"; body: "Type right away. Microphone setup is optional." }
            Point { icon: "history"; title: "Choose how to run it"; body: "Try a demo, run a model with Ollama, or connect an API provider." }
            Point { icon: "settings"; title: "You stay in control"; body: "Nothing goes to a cloud provider unless you turn that on." }
        }

        // ---- 1 Microphone
        Column {
            visible: root.step === 1
            anchors.centerIn: parent
            width: root.colWidth
            spacing: 18
            Headline { text: "Choose your microphone" }
            Lead { text: "Pick the microphone Nina should listen to, then test it." }
            Item { width: 1; height: 6 }
            Select {
                width: Math.min(420, parent.width); anchors.horizontalCenter: parent.horizontalCenter
                options: root.inputOptions; current: Settings.values["voice.inputDevice"]
                placeholder: "Saved device not found, using the system default"
                accessibleName: "Microphone"
                onPicked: function (val) {
                    Settings.set("voice.inputDevice", val)
                    if (MicTest.running) { MicTest.stop(); MicTest.start() }  // re-test on the new device
                }
            }
            Rectangle {
                id: track
                width: Math.min(420, parent.width); height: 12; radius: 6
                anchors.horizontalCenter: parent.horizontalCenter
                color: Theme.s2; border.color: Theme.line1
                Rectangle {
                    width: MicTest.live ? Math.max(0, Math.min(1, MicTest.level)) * parent.width : 0; height: parent.height; radius: 6
                    color: Theme.cyan
                    Behavior on width { NumberAnimation { duration: 60 } }
                }
                Accessible.role: Accessible.ProgressBar
                Accessible.name: "Microphone level"
            }
            Text {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                text: !MicTest.running ? "Press Test microphone, then say something."
                    : MicTest.live ? "Listening. The bar should move when you speak."
                    : "No microphone was found, so there is nothing to measure. You can continue and set one up later."
                color: MicTest.running && !MicTest.live ? "#FFB840" : Theme.t3
                font.family: Theme.fontUi; font.pixelSize: 14
            }
            AppButton {
                anchors.horizontalCenter: parent.horizontalCenter
                text: MicTest.running ? "Stop test" : "Test microphone"; icon: "mic"; implicitHeight: 42
                onClicked: MicTest.running ? MicTest.stop() : MicTest.start()
            }
        }

        // ---- 2 AI
        Column {
            visible: root.step === 2
            anchors.centerIn: parent
            width: root.colWidth
            spacing: 18
            Headline { text: "Where should answers come from?" }
            Lead { text: "Choose where Nina gets its replies. You can also try the demo without a model or API key." }
            Item { width: 1; height: 6 }
            Select {
                width: Math.min(420, parent.width); anchors.horizontalCenter: parent.horizontalCenter
                options: root.providerOptions; current: Settings.values["ai.providerId"]
                accessibleName: "Provider"
                onPicked: function (val) { Settings.set("ai.providerId", val) }
            }
            Text {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; lineHeight: 1.35
                text: "Choose a model and, for API providers, save a key and enable cloud requests in AI Configuration. Preview mode sends nothing."
                color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14
            }
        }

        // ---- 3 Ready
        Column {
            visible: root.step === 3
            anchors.centerIn: parent
            width: root.colWidth
            spacing: 20
            Headline { text: "You're ready" }
            Lead { text: "You can type on Home. If voice is configured, Space starts listening and Esc stops it." }
            Item { width: 1; height: 6 }
            Column {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 14
                component Key: RowLayout {
                    property string key: ""
                    property string key2: ""
                    property string label: ""
                    spacing: 12
                    KeyCap { text: parent.key }
                    KeyCap { visible: parent.key2 !== ""; text: parent.key2 }
                    Text { text: parent.label; color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 15 }
                }
                Key { key: "Space"; label: "Talk to Nina" }
                Key { key: "Esc"; label: "Stop listening or speaking" }
                Key { key: "Ctrl"; key2: "K"; label: "Type instead" }
            }
            Text {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                text: "You can change anything here later in Settings."
                color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14
            }
        }
    }

    // -------------------------------------------------------------- footer
    Item {
        id: footer
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 28 }
        height: 48
        Item {
            width: root.colWidth; height: parent.height; anchors.horizontalCenter: parent.horizontalCenter
            AppButton {
                anchors { left: parent.left; verticalCenter: parent.verticalCenter }
                text: root.step === 0 ? "Skip setup" : root.step === 1 ? "Skip mic" : root.step === 3 ? "Set up model" : "Back"
                implicitHeight: 42
                onClicked: {
                    if (root.step === 0) root.finish()
                    else if (root.step === 1) root.step++
                    else if (root.step === 3) { root.modelSetupRequested(); root.finish() }
                    else root.step--
                }
            }
            Row {
                anchors.centerIn: parent
                spacing: 8
                Repeater {
                    model: root.lastStep + 1
                    Rectangle {
                        width: index === root.step ? 22 : 8; height: 8; radius: 4
                        color: index === root.step ? Theme.cyan : (index < root.step ? Theme.cyanDeep : Theme.s3)
                        Behavior on width { NumberAnimation { duration: Theme.durHover } }
                    }
                }
            }
            AppButton {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                primary: true; implicitHeight: 42; implicitWidth: 150
                text: root.step === root.lastStep ? "Open chat" : "Continue"
                onClicked: root.step === root.lastStep ? root.finish() : root.step++
            }
        }
    }
    focus: true
    Keys.onReturnPressed: root.step === root.lastStep ? root.finish() : root.step++
}
