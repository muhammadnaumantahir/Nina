import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

// Settings: Voice & Audio, AI Configuration, General (design spec, screens 07-09).
Item {
    id: root
    property string autoKeyProvider: ""
    readonly property bool gatewayTest: v["ai.providerId"] === "freellmapi"
    readonly property bool ninaAuto: v["ai.providerId"] === "cloud_auto"
    readonly property bool autoRoute: v["ai.providerId"] === "google_gemini"
    readonly property bool colibri: v["ai.providerId"] === "colibri"
    property string tab: "voice"
    signal openPage(string name)
    onTabChanged: scroller.contentY = 0
    readonly property var v: Settings.values
    readonly property var prov: Settings.currentProvider
    readonly property real colWidth: Math.min(Math.max(260, width - tabs.width - 52), 820)

    readonly property var inputOptions: [{ label: "System default", value: "" }].concat(
        Devices.inputs.map(function (d) { return { label: d.name, value: d.id } }))
    readonly property var outputOptions: [{ label: "System default", value: "" }].concat(
        Devices.outputs.map(function (d) { return { label: d.name, value: d.id } }))
    readonly property var providerOptions: [{ label: "Demo preview (no requests)", value: "" }].concat(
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
        width: root.width >= 770 ? 216 : 164
        Column {
            width: parent.width - 16
            spacing: 4
            Text { text: "Settings"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 24; bottomPadding: 12 }
            Tab { key: "voice"; label: "Voice & Audio"; icon: "mic" }
            Tab { key: "ai"; label: "Models & API"; icon: "chat" }
            Tab { key: "general"; label: "General"; icon: "settings" }
            Text { text: "More"; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12; topPadding: 14; leftPadding: 14; bottomPadding: 4 }
            NavItem { width: parent.width; label: "Permissions"; onClicked: root.openPage("permissions") }
            NavItem { width: parent.width; label: "Memory and brain"; onClicked: root.openPage("memory") }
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
            x: Math.max(20, (scroller.width - root.colWidth) / 2)
            width: root.colWidth
            height: root.tab === "voice" ? voicePage.height : root.tab === "ai" ? aiPage.height : generalPage.height

            // ===================== Voice & Audio =====================
            Column {
                id: voicePage
                visible: root.tab === "voice"
                width: parent.width
                spacing: 0
                Text { text: "Voice & Audio"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 28; bottomPadding: 14 }
                Row {
                    spacing: 8
                    bottomPadding: 14
                    AppButton { text: "Voice ID"; onClicked: DesktopTools.route("voice status") }
                    AppButton { text: "Enroll voice"; onClicked: DesktopTools.route("learn my voice") }
                    AppButton { text: "Forget voice"; danger: true; onClicked: DesktopTools.route("forget my voice") }
                }
                property bool invalidModel: false
                Dialogs.FileDialog {
                    id: speechPicker
                    title: "Choose a local Whisper model"
                    nameFilters: ["Whisper model (*.bin)"]
                    onAccepted: voicePage.invalidModel = !Settings.selectSpeechModel(selectedFile)
                }
                Banner {
                    warn: voicePage.invalidModel
                    text: voicePage.invalidModel ? "Choose a non-empty local .bin file."
                        : root.v["voice.whisperModel"] !== Settings.startupSpeechModel
                        ? "Restart Nina to apply the speech model."
                        : (Assistant.speechInputAvailable ? "Whisper configured." :
                           "Install whisper-cli on PATH and choose a GGML model for offline input.")
                          + (Assistant.speechOutputAvailable ? " " + Assistant.speechEngine + " ready." :
                             " Windows SAPI playback is unavailable.")
                }
                SettingRow {
                    width: parent.width
                    title: "Speech recognition"
                    description: "Auto detects the language. Select English or Urdu for faster recognition."
                    Select {
                        width: 202
                        options: [{ label: "Auto", value: "auto" }, { label: "English", value: "en" }, { label: "Urdu · اردو", value: "ur" }]
                        current: root.v["voice.language"]
                        accessibleName: "Speech recognition language"
                        onPicked: function(val) { Settings.set("voice.language", val) }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Natural offline voices"
                    description: "Use Piper when installed. Lessac speaks English and Aegis speaks Urdu."
                    Toggle { accessibleName: "Natural offline voices"; checked: root.v["voice.neural"]; onToggled: function(on) { Settings.set("voice.neural", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Hands-free follow-up"
                    description: "With Hey Nina enabled, accept one more spoken question after a reply without the wake word. Say Stop to end."
                    Toggle { accessibleName: "Hands-free follow-up"; checked: root.v["voice.followup"]; onToggled: function(on) { Settings.set("voice.followup", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Offline speech model"
                    description: root.v["voice.whisperModel"].split(/[\\/]/).pop() || "Use NINA_WHISPER_MODEL if configured."
                    Row {
                        spacing: 8
                        AppButton { text: "Choose file"; onClicked: speechPicker.open() }
                        AppButton {
                            text: "Clear"
                            visible: !!root.v["voice.whisperModel"]
                            onClicked: {
                                Settings.set("voice.whisperModel", "")
                                voicePage.invalidModel = false
                            }
                        }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Microphone"
                    description: "Used for listening and the live level while listening."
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
                    description: "Piper uses this speaker. Windows speech uses the system default."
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
                Text { text: "Models & API"; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 31; bottomPadding: 14 }
                property string view: "hub"
                Segmented {
                    options: [{label: "Keys and chat models", value: "hub"}, {label: "Local and advanced", value: "advanced"}]
                    current: aiPage.view
                    onPicked: function (val) { aiPage.view = val }
                }
                Item { width: 1; height: 12 }
                ModelHubPanel { width: parent.width; visible: aiPage.view === "hub" }
                Column {
                    width: parent.width
                    visible: aiPage.view === "advanced"
                Banner {
                    text: !root.v["ai.providerId"]
                        ? "Preview mode uses scripted replies. Choose Ollama or Colibri for local chat or an API provider for cloud chat."
                        : root.ninaAuto ? "Nina Auto selects from enabled providers and switches when a model fails."
                        : root.prov.provider_type === "cloud"
                          ? "CLOUD ROUTE  •  Requests go only to the selected provider after permission. Provider fees may apply."
                          : "ON DEVICE  •  Messages stay on this computer. Nina will not fall back to cloud."
                }
                Item { width: 1; height: 12 }
                SectionTitle { text: "1. Choose where Nina runs" }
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
                Column {
                    width: parent.width
                    visible: root.ninaAuto
                    spacing: 8
                    SectionTitle { text: "Cloud providers" }
                    SettingRow {
                        width: parent.width
                        title: "Add or update a key"
                        description: "Select a provider and paste its API key. Keys are saved in your system credential manager."
                        Column {
                            spacing: 8
                            Select {
                                width: 240
                                options: Settings.autoProviders.map(function (p) { return {label: p.label, value: p.id} })
                                current: root.autoKeyProvider
                                placeholder: "Choose provider"
                                accessibleName: "Auto provider to configure"
                                onPicked: function (id) {
                                    root.autoKeyProvider = id
                                    autoKey.clear()
                                }
                            }
                            TextBox {
                                id: autoKey
                                width: 240
                                password: true
                                enabled: !!root.autoKeyProvider && Settings.secureStorageAvailable
                                placeholder: root.autoKeyProvider === "cloudflare" ? "account_id:token" : "Paste API key"
                                accessibleName: "Auto provider API key"
                                onCommitted: function (value) {
                                    if (value && Settings.saveAutoProviderKey(root.autoKeyProvider, value)) clear()
                                }
                            }
                            AppButton {
                                text: "Save provider key"
                                primary: true
                                enabled: !!root.autoKeyProvider && Settings.secureStorageAvailable
                                onClicked: {
                                    if (Settings.saveAutoProviderKey(root.autoKeyProvider, autoKey.text)) autoKey.clear()
                                }
                            }
                        }
                    }
                    Repeater {
                        model: Settings.autoProviders.filter(function (p) { return p.configured })
                        delegate: SettingRow {
                            required property var modelData
                            width: parent.width
                            title: modelData.label
                            description: modelData.enabled ? "Enabled for Nina Auto" : "Paused"
                            Row {
                                spacing: 8
                                Toggle {
                                    accessibleName: "Use " + modelData.label + " in Nina Auto"
                                    checked: modelData.enabled
                                    onToggled: function (on) { Settings.setAutoProviderEnabled(modelData.id, on) }
                                }
                                AppButton {
                                    text: "Remove key"
                                    danger: true
                                    onClicked: Settings.removeAutoProviderKey(modelData.id)
                                }
                            }
                        }
                    }
                }
                RowLayout {
                    visible: root.v["ai.providerId"] === "ollama"
                    height: 44
                    spacing: 10
                    Toggle {
                        id: advancedAddress
                        checked: !!root.v["ai.baseUrl"]
                        accessibleName: "Show advanced Ollama address"
                        onToggled: function (on) { checked = on }
                    }
                    Text {
                        text: "Show advanced Ollama address"
                        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 12
                    }
                }
                SectionTitle { visible: !!root.v["ai.providerId"]; text: "2. Pick your model" }
                SettingRow {
                    width: parent.width
                    visible: root.colibri || root.v["ai.providerId"] === "custom_openai_compatible" || (root.v["ai.providerId"] === "ollama" && advancedAddress.checked)
                    title: "Server address"
                    description: root.colibri ? "Start coli serve. Leave blank for port 8000." : root.v["ai.providerId"] === "ollama" ? "Leave blank to use local Ollama on port 11434." : "HTTPS base URL for your OpenAI-compatible service."
                    TextBox {
                        id: baseUrl
                        width: 300
                        enabled: root.v["ai.providerId"] !== ""
                        placeholder: root.colibri ? "http://127.0.0.1:8000/v1" : root.v["ai.providerId"] === "ollama" ? "http://127.0.0.1:11434" : "https://…/v1"
                        accessibleName: "Server address"
                        valid: text === "" || /^https?:\/\/\S+$/i.test(text)
                        text: root.v["ai.baseUrl"]
                        onCommitted: function (t) { if (valid) Settings.set("ai.baseUrl", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: !!root.v["ai.providerId"] && !root.ninaAuto
                    title: root.autoRoute || root.gatewayTest ? "Model override (optional)" : "Model name"
                    description: root.gatewayTest ? "Leave blank for the local FreeLLMAPI fallback chain." : root.v["ai.providerId"] === "ollama"
                        ? "Enter a tag to download, or select an installed model below."
                        : root.autoRoute
                            ? "Leave blank for Auto, or pin a Gemini model."
                            : "Use the exact model ID from your provider."
                    TextBox {
                        width: 300
                        enabled: root.v["ai.providerId"] !== ""
                        placeholder: root.v["ai.providerId"] === "ollama" ? "qwen3:4b" : root.autoRoute ? "Auto" : "Provider model ID"
                        accessibleName: "Model"
                        text: root.v["ai.model"]
                        onCommitted: function (t) { Settings.set("ai.model", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.prov.provider_type === "local"
                    title: "Low memory"
                    description: root.colibri ? "Shorter chat history and up to 256 reply tokens. Colibri controls disk streaming." : "2K context, up to 256 reply tokens. Unloads after each reply. Voice follow-ups keep the model ready for 90 seconds."
                    Toggle {
                        accessibleName: "Low memory"
                        checked: root.v["ai.lowMemory"]
                        onToggled: function (on) { Settings.set("ai.lowMemory", on) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.prov.provider_type === "local" || root.autoRoute
                    title: root.autoRoute ? "Gemini models" : root.colibri ? "Colibri models" : "Installed models"
                    description: root.autoRoute
                        ? "Discover chat models available to your API key."
                        : root.colibri ? "Find the model served by your local Colibri installation." : "Start Ollama, then find a model on this computer. Downloads use internet and disk space."
                    Column {
                        spacing: 8
                        Row {
                            spacing: 8
                            AppButton {
                                visible: root.autoRoute
                                text: "Use Auto"
                                enabled: !ModelTools.busy && !!root.v["ai.model"]
                                onClicked: Settings.set("ai.model", "")
                            }
                            AppButton { text: "Find models"; enabled: !ModelTools.busy; onClicked: ModelTools.listModels() }
                            AppButton {
                                visible: root.v["ai.providerId"] === "ollama"; text: "Download"; enabled: !ModelTools.busy && !!root.v["ai.model"]
                                onClicked: ModelTools.pullModel(root.v["ai.model"])
                            }
                        }
                        Select {
                            width: 260; visible: ModelTools.models.length > 0
                            options: Array.from(ModelTools.models, function (model) { return {label: model, value: model} })
                            current: root.v["ai.model"]
                            accessibleName: "Choose discovered model"
                            placeholder: "Select model"
                            onPicked: function (model) { Settings.set("ai.model", model) }
                        }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] === "ollama"
                    title: "Urdu voice model"
                    description: "Optional local model for spoken Urdu questions."
                    TextBox {
                        width: 300; accessibleName: "Urdu voice model"; placeholder: "Use chat model"
                        text: root.v["ai.urduModel"]
                        onCommitted: function(t) { Settings.set("ai.urduModel", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] === "ollama"
                    title: "Vision model"
                    description: "Use a local model that can read images."
                    TextBox {
                        width: 300; accessibleName: "Vision model"; placeholder: "Use chat model"
                        text: root.v["ai.visionModel"]
                        onCommitted: function(t) { Settings.set("ai.visionModel", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] === "ollama"
                    title: "Coding model"
                    description: "Used for editor proposals and supervised repairs."
                    TextBox {
                        width: 300; accessibleName: "Coding model"; placeholder: "Use chat model"
                        text: root.v["ai.codingModel"]
                        onCommitted: function(t) { Settings.set("ai.codingModel", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] === "ollama"
                    title: "Backup model"
                    description: "If chat fails, retry once on the same Ollama server. Clear to disable."
                    TextBox {
                        width: 300
                        accessibleName: "Backup model"
                        placeholder: "Optional installed model tag"
                        text: root.v["ai.localBackup"]
                        onCommitted: function (t) { Settings.set("ai.localBackup", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.prov.provider_type === "local"
                    title: "Chat preferences"
                    description: "Saved on this PC and included in each local chat. Clear to forget."
                    TextBox {
                        width: 300
                        accessibleName: "Chat preferences"
                        placeholder: "e.g. Reply in Roman Urdu"
                        text: root.v["ai.localPreference"]
                        onCommitted: function (t) { Settings.set("ai.localPreference", t) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.prov.provider_type === "cloud" && !root.ninaAuto
                    title: root.gatewayTest ? "FreeLLMAPI unified key" : root.prov.credential_required ? "API key" : "API key (optional)"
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
                            width: 210; password: true; placeholder: root.v["ai.providerId"] === "cloudflare" ? "account_id:token" : "Paste key"
                            accessibleName: "API key"
                            onCommitted: function (t) { if (t !== "" && Settings.saveApiKey(t)) clear() }
                        }
                        AppButton {
                            visible: !Settings.hasApiKey; text: "Save"; primary: true; implicitHeight: 42
                            onClicked: { if (Settings.saveApiKey(keyBox.text)) keyBox.clear() }
                        }
                    }
                }
                Item { width: 1; height: Settings.keyError !== "" || (!Settings.secureStorageAvailable && root.prov.provider_type === "cloud") ? 12 : 0 }
                Banner {
                    visible: Settings.keyError !== "" || (!Settings.secureStorageAvailable && root.prov.provider_type === "cloud")
                    warn: true
                    text: Settings.keyError !== "" ? Settings.keyError
                        : "No secure credential storage was found, so API keys can't be saved. Nina won't fall back to storing them in a file."
                }
                Item { width: 1; height: 18 }
                SectionTitle { text: "3. Privacy & connection test"; visible: root.v["ai.providerId"] !== "" }
                SettingRow {
                    width: parent.width
                    visible: root.prov.provider_type === "cloud"
                    title: "Allow cloud requests"
                    description: root.gatewayTest ? "The local gateway can forward your message and recent chat turns to the providers enabled in its fallback chain." : root.ninaAuto
                        ? "Nina can send your message and recent chat turns to the enabled cloud providers above."
                        : "Sends your message and recent turns from the open conversation to this provider. Off by default and reset when the route changes."
                    Toggle {
                        accessibleName: "Allow cloud requests for the selected provider"
                        checked: root.v["ai.cloudApproved"]
                        onToggled: function (on) { Settings.set("ai.cloudApproved", on) }
                    }
                }
                SettingRow {
                    width: parent.width
                    visible: root.v["ai.providerId"] !== ""
                    title: "Test selected model"
                    description: root.prov.provider_type === "cloud"
                        ? "Sends a short test prompt. This may use API credits."
                        : "Sends a short test prompt to the local server."
                    Row {
                        spacing: 8
                        AppButton {
                            text: "Test connection"; primary: true
                            enabled: !ModelTools.busy && (!!root.v["ai.model"] || root.autoRoute || root.ninaAuto || root.gatewayTest)
                            onClicked: ModelTools.testConnection()
                        }
                        AppButton { text: "Cancel"; visible: ModelTools.busy; onClicked: ModelTools.cancel() }
                    }
                }
                Banner { visible: ModelTools.message !== ""; warn: ModelTools.hasError; text: ModelTools.message }
            }
            }

            // ===================== General =====================
            Column {
                id: generalPage
                function saveList(value) {
                    memoryError.visible = !Settings.set("memory.notes", value)
                    if (!memoryError.visible) notes.text = root.v["memory.notes"]
                }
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
                    title: "Recall local memory"
                    description: "Turn off to pause notes and history recall. Saved notes remain until you remove them."
                    Toggle { accessibleName: "Recall notes"; checked: root.v["memory.enabled"]; onToggled: function(on) { Settings.set("memory.enabled", on) } }
                }
                SettingRow {
                    width: parent.width
                    title: "Recall past conversations"
                    description: "Optional. Matching excerpts from other saved user messages are supplied only to local models. Deleting history removes its source."
                    Toggle { accessibleName:"Recall past conversations"; checked:root.v["memory.historyRecall"]; onToggled:function(on){Settings.set("memory.historyRecall",on)} }
                }
                SettingRow {
                    width: parent.width
                    title: "Local memory"
                    description: "One fact per line. Matching notes go to local chats only. Saved as plain text on this PC. Clear and save to forget."
                    Column {
                        spacing: 6
                        ScrollView {
                            width: 290; height: 105
                            TextArea {
                                id: notes
                                objectName: "memoryNotes"
                                Accessible.name: "Personal notes"
                                text: root.v["memory.notes"]
                                wrapMode: TextEdit.Wrap
                                color: Theme.t1
                                background: Rectangle { color: Theme.input; radius: 8 }
                            }
                        }
                        AppButton {
                            text: notes.length > 4000 ? "Limit 4000 characters" : notes.text.trim() === root.v["memory.notes"] ? "Saved" : "Save notes"
                            enabled: notes.length <= 4000 && notes.text.trim() !== root.v["memory.notes"]
                            onClicked: {
                                memoryError.visible = !Settings.set("memory.notes", notes.text)
                                if (!memoryError.visible) notes.text = root.v["memory.notes"]
                            }
                        }
                        Text { id: memoryError; visible: false; color: Theme.err; text: "Could not save. Check disk access." }
                    }
                }
                Repeater {
                    model: root.v["memory.notes"] ? root.v["memory.notes"].split("\n") : []
                    SettingRow {
                        required property int index
                        required property string modelData
                        width: generalPage.width
                        title: "Note " + (index + 1)
                        description: modelData
                        AppButton {
                            property bool confirm: false
                            text: confirm ? "Confirm forget" : "Forget"
                            danger: confirm
                            enabled: notes.text.trim() === root.v["memory.notes"]
                            onClicked: {
                                if (!confirm) { confirm = true; return }
                                const list = root.v["memory.notes"].split("\n")
                                list.splice(index, 1)
                                generalPage.saveList(list.join("\n"))
                            }
                        }
                    }
                }
                SettingRow {
                    width: parent.width
                    title: "Reduce motion"
                    description: "Calms the ribbons on Home and removes the drifting particles."
                    Toggle { accessibleName: "Reduce motion"; checked: root.v["general.reduceMotion"]; onToggled: function (on) { Settings.set("general.reduceMotion", on) } }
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
                SectionTitle { text: "Software DNA" }
                Repeater {
                    model: Settings.dnaComponents
                    delegate: SettingRow {
                        required property var modelData
                        width: generalPage.width
                        title: modelData.title
                        description: modelData.description
                    }
                }
                Item { width: 1; height: 18 }
                SectionTitle { text: "Memory types" }
                Repeater {
                    model: Settings.memoryTypes
                    delegate: SettingRow {
                        required property var modelData
                        width: generalPage.width
                        title: modelData.title
                        description: modelData.storage + ". " + modelData.description
                    }
                }
                Item { width: 1; height: 18 }
                SectionTitle { text: "About" }
                SettingRow {
                    width: parent.width
                    title: "Nina " + Settings.version
                    description: "History and settings are stored on this computer. The selected cloud model receives the current conversation context only when allowed."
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
