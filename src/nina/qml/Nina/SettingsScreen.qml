import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Settings: Voice & Audio, AI Configuration, General (design spec, screens 07-09).
Item {
    id: root
    property string tab: "voice"
    readonly property var v: Settings.values
    readonly property var prov: Settings.currentProvider
    readonly property real colWidth: Math.min(width - 280 - 64, 760)

    readonly property var inputOptions: [{ label: "System default", value: "" }].concat(
        Devices.inputs.map(function (d) { return { label: d.name, value: d.id } }))
    readonly property var outputOptions: [{ label: "System default", value: "" }].concat(
        Devices.outputs.map(function (d) { return { label: d.name, value: d.id } }))
    readonly property var providerOptions: [{ label: "Not selected", value: "" }].concat(
        Settings.providers.map(function (p) { return { label: p.display_name, value: p.provider_id } }))
    readonly property var profileOptions: Settings.profiles.map(function (p) { return { label: p.display_name, value: p.profile_id } })
    readonly property var retentionOptions: [
        { label: "Keep all", value: 0 }, { label: "7 days", value: 7 }, { label: "30 days", value: 30 },
        { label: "90 days", value: 90 }, { label: "1 year", value: 365 }]
    function profileText(id) {
        for (var i = 0; i < Settings.profiles.length; i++)
            if (Settings.profiles[i].profile_id === id) return Settings.profiles[i].description
        return ""
    }

    component Bar: ScrollBar {
        id: sb
        background: null
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: sb.pressed ? Theme.t3 : Theme.s3; opacity: sb.size < 1 ? 1 : 0 }
    }
    component Banner: Rectangle {
        property string text: ""
        property bool warn: false
        width: parent ? parent.width : 400
        height: msg.implicitHeight + 24
        radius: Theme.radiusControl
        color: warn ? Qt.rgba(1, 0.72, 0.25, 0.08) : Qt.rgba(0.18, 0.88, 0.96, 0.06)
        border.color: warn ? Qt.rgba(1, 0.72, 0.25, 0.35) : Qt.rgba(0.18, 0.88, 0.96, 0.22)
        RowLayout {
            anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
            spacing: 12
            Icon { name: "alert"; size: 18; color: warn ? "#FFB840" : Theme.cyan; visible: warn }
            Text {
                id: msg
                Layout.fillWidth: true; wrapMode: Text.WordWrap; lineHeight: 1.35
                text: parent.parent.text
                color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
            }
        }
    }
    component SectionTitle: Text {
        color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold
        font.letterSpacing: 1.2; font.capitalization: Font.AllUppercase
        topPadding: 10
    }
    component Tab: Rectangle {
        property string key: ""
        property string label: ""
        property string icon: ""
        readonly property bool on: root.tab === key
        width: parent.width; height: 46; radius: Theme.radiusControl
        color: on ? Theme.s2 : (m.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
        border.color: on ? Theme.line2 : "transparent"
        Row {
            anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
            spacing: 12
            Icon { name: icon; size: 18; color: on ? Theme.cyan : Theme.t2 }
            Text { text: label; color: on ? Theme.t1 : Theme.t2; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: on ? Font.DemiBold : Font.Medium; anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea { id: m; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.tab = key }
        activeFocusOnTab: true
        Keys.onReturnPressed: root.tab = key
        Keys.onSpacePressed: root.tab = key
        Accessible.role: Accessible.PageTab
        Accessible.name: label
    }

    // ------------------------------------------------------------ tab list
    Item {
        id: tabs
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; leftMargin: 20; topMargin: 8 }
        width: 240
        Column {
            width: parent.width - 16
            spacing: 4
            Text { text: "Settings"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 24; bottomPadding: 12 }
            Tab { key: "voice"; label: "Voice & Audio"; icon: "mic" }
            Tab { key: "ai"; label: "AI Configuration"; icon: "chat" }
            Tab { key: "general"; label: "General"; icon: "settings" }
        }
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.line1 }
    }

    // --------------------------------------------------------------- pages
    Flickable {
        id: scroller
        anchors { left: tabs.right; right: parent.right; top: parent.top; bottom: parent.bottom; topMargin: 8 }
        contentWidth: width
        contentHeight: stack.height + 48
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: Bar {}

        Item {
            id: stack
            x: Math.max(32, (scroller.width - root.colWidth) / 2)
            width: root.colWidth
            height: root.tab === "voice" ? voicePage.height : root.tab === "ai" ? aiPage.height : generalPage.height

            // ===================== Voice & Audio =====================
            Column {
                id: voicePage
                visible: root.tab === "voice"
                width: parent.width
                spacing: 0
                Text { text: "Voice & Audio"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 28; bottomPadding: 14 }
                SettingRow {
                    width: parent.width
                    title: "Microphone"
                    description: "Used for listening and the live level on Home."
                    Select {
                        width: 300; options: root.inputOptions; current: root.v["voice.inputDevice"]
                        placeholder: "Saved device not found, using the system default"
                        accessibleName: "Microphone"
                        onPicked: function (val) { Settings.set("voice.inputDevice", val) }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Speaker"
                    description: "Saved now; used once a speech provider is connected."
                    Select {
                        width: 300; options: root.outputOptions; current: root.v["voice.outputDevice"]
                        placeholder: "Saved device not found, using the system default"
                        accessibleName: "Speaker"
                        onPicked: function (val) { Settings.set("voice.outputDevice", val) }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Speak replies aloud"
                    description: "When off, Nina shows her reply as text and stays quiet."
                    Toggle { accessibleName: "Speak replies aloud"; checked: root.v["voice.speakReplies"]; onToggled: function (on) { Settings.set("voice.speakReplies", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Speaking speed"
                    description: "How fast Nina speaks."
                    Row {
                        spacing: 14
                        Slider {
                            id: rate
                            width: 200; from: 0.5; to: 2.0; stepSize: 0.05
                            value: root.v["voice.speechRate"]
                            function commit() { Settings.set("voice.speechRate", value) }
                            onPressedChanged: if (!pressed) commit()
                            onMoved: if (!pressed) commit()
                            Accessible.name: "Speaking speed"
                            background: Rectangle {
                                x: rate.leftPadding; y: rate.topPadding + rate.availableHeight / 2 - height / 2
                                width: rate.availableWidth; height: 4; radius: 2; color: Theme.s3
                                Rectangle { width: rate.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.cyan }
                            }
                            handle: Rectangle {
                                x: rate.leftPadding + rate.visualPosition * (rate.availableWidth - width)
                                y: rate.topPadding + rate.availableHeight / 2 - height / 2
                                width: 20; height: 20; radius: 10; color: Theme.t1
                                border.color: rate.activeFocus ? Theme.cyan : "transparent"; border.width: 2
                            }
                        }
                        Text { anchors.verticalCenter: parent.verticalCenter; width: 44; text: rate.value.toFixed(2) + "×"; color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13 }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Start muted"
                    description: "Nina opens with the microphone muted."
                    Toggle { accessibleName: "Start muted"; checked: root.v["voice.muteOnStart"]; onToggled: function (on) { Settings.set("voice.muteOnStart", on) } }
                }
            }

            // ===================== AI Configuration =====================
            Column {
                id: aiPage
                visible: root.tab === "ai"
                width: parent.width
                spacing: 0
                Text { text: "AI Configuration"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 28; bottomPadding: 14 }
                Banner {
                    text: "Nina answers with the built-in demo provider for now. These choices are saved for the AI gateway and apply once a provider is connected."
                }
                Item { width: 1; height: 12 }
                SettingRow {
                    width: parent.width
                    title: "Provider"
                    description: root.prov.provider_type === "local" ? "Runs on this computer."
                        : root.prov.provider_type === "cloud" ? "Requests leave this computer." : "Choose where Nina's answers come from."
                    Select {
                        width: 300; options: root.providerOptions; current: root.v["ai.providerId"]
                        accessibleName: "Provider"
                        onPicked: function (val) { Settings.set("ai.providerId", val) }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Server address"
                    description: "Optional. Leave empty to use the provider's default address."
                    TextBox {
                        id: baseUrl
                        width: 300
                        enabled: root.v["ai.providerId"] !== ""
                        placeholder: "https://…"
                        accessibleName: "Server address"
                        valid: text === "" || /^https?:\/\/\S+$/i.test(text)
                        text: root.v["ai.baseUrl"]
                        onCommitted: function (t) { if (valid) Settings.set("ai.baseUrl", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Model"
                    description: "The model name to request."
                    TextBox {
                        width: 300
                        enabled: root.v["ai.providerId"] !== ""
                        placeholder: "Model name"
                        accessibleName: "Model"
                        text: root.v["ai.model"]
                        onCommitted: function (t) { Settings.set("ai.model", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] !== ""
                    title: root.prov.credential_required ? "API key" : "API key (optional)"
                    description: !Settings.secureStorageAvailable
                        ? "Keys are stored in your system's credential manager, which isn't available here."
                        : Settings.hasApiKey ? "Saved in your system's credential manager. Nina never shows it again."
                        : "Stored in your system's credential manager, never in Nina's files."
                    Row {
                        spacing: 8
                        visible: Settings.secureStorageAvailable
                        Text {
                            visible: Settings.hasApiKey
                            anchors.verticalCenter: parent.verticalCenter
                            text: "Saved " + Settings.keyHint
                            color: Theme.ok; font.family: Theme.fontUi; font.pixelSize: 14
                            rightPadding: 8
                        }
                        AppButton { visible: Settings.hasApiKey; text: "Remove"; danger: true; icon: "trash"; implicitHeight: 40; onClicked: Settings.clearApiKey() }
                        TextBox {
                            id: keyBox
                            visible: !Settings.hasApiKey
                            width: 210; password: true; placeholder: "Paste key"
                            accessibleName: "API key"
                            onCommitted: function (t) { if (t !== "" && Settings.saveApiKey(t)) clear() }
                        }
                        AppButton {
                            visible: !Settings.hasApiKey; text: "Save"; primary: true; implicitHeight: 42
                            onClicked: { if (Settings.saveApiKey(keyBox.text)) keyBox.clear() }
                        }
                    }
                }
                Item { width: 1; height: Settings.keyError !== "" || (!Settings.secureStorageAvailable && root.v["ai.providerId"] !== "") ? 12 : 0 }
                Banner {
                    visible: Settings.keyError !== "" || (!Settings.secureStorageAvailable && root.v["ai.providerId"] !== "")
                    warn: true
                    text: Settings.keyError !== "" ? Settings.keyError
                        : "No secure credential storage was found, so API keys can't be saved. Nina won't fall back to storing them in a file."
                }
                Item { width: 1; height: 18 }
                SectionTitle { text: "Routing" }
                SettingRow {
                    width: parent.width
                    title: "Routing profile"
                    description: root.profileText(root.v["ai.routingProfile"])
                    Segmented { options: root.profileOptions; current: root.v["ai.routingProfile"]; onPicked: function (val) { Settings.set("ai.routingProfile", val) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Allow cloud fallback"
                    description: "If a local model can't answer, Nina may send the request to a cloud provider. Off by default."
                    Toggle { accessibleName: "Allow cloud fallback"; checked: root.v["ai.allowRemoteFallback"]; onToggled: function (on) { Settings.set("ai.allowRemoteFallback", on) } }
                }
            }

            // ===================== General =====================
            Column {
                id: generalPage
                visible: root.tab === "general"
                width: parent.width
                spacing: 0
                Text { text: "General"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 28; bottomPadding: 14 }
                Banner {
                    visible: Settings.settingsRecovered
                    warn: true
                    text: "Your settings file couldn't be read, so defaults were restored. The old file was kept as settings.json.bak."
                }
                Item { width: 1; height: Settings.settingsRecovered ? 12 : 0 }
                SettingRow {
                    width: parent.width
                    title: "Reduce motion"
                    description: "Calms the ribbons on Home and removes the drifting particles."
                    Toggle { accessibleName: "Reduce motion"; checked: root.v["general.reduceMotion"]; onToggled: function (on) { Settings.set("general.reduceMotion", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Show keyboard hints"
                    description: "Shows the Space, Esc and Ctrl+K reminders on Home."
                    Toggle { accessibleName: "Show keyboard hints"; checked: root.v["general.showShortcutHints"]; onToggled: function (on) { Settings.set("general.showShortcutHints", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Keep history for"
                    description: "Conversations older than this are deleted the next time Nina starts. Changing it deletes nothing right away."
                    Segmented { options: root.retentionOptions; current: root.v["general.historyRetentionDays"]; onPicked: function (val) { Settings.set("general.historyRetentionDays", val) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Welcome tour"
                    description: "Run the first-launch setup again."
                    AppButton { text: "Show again"; implicitHeight: 40; onClicked: Settings.set("general.onboardingDone", false) }
                }
                Item { width: 1; height: 18 }
                SectionTitle { text: "About" }
                SettingRow {
                    width: parent.width
                    title: "Nina " + Settings.version
                    description: "Conversations and settings are stored on this computer only."
                    Item { width: 1; height: 1 }
                }
                SettingRow {
                    width: parent.width
                    title: "Data folder"
                    description: Settings.dataFolder
                    Item { width: 1; height: 1 }
                }
            }
        }
    }
}
