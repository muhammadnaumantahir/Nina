import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// Keys and chat models. All logic lives in Settings.hub.
ColumnLayout {
    id: root
    spacing: 12
    readonly property var hub: Settings.hub
    property string page: "keys"
    property string mode: "key"
    property bool adding: false
    property string pid: ""
    property string find: ""
    property bool showAll: false

    function matches(t) { return t.toLowerCase().indexOf(find.toLowerCase()) >= 0 }

    component Label: Text {
        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
        textFormat: Text.PlainText; elide: Text.ElideRight
    }
    component Line: Rectangle {
        default property alias content: inner.data
        Layout.fillWidth: true; implicitHeight: 54
        radius: Theme.radiusControl; color: Theme.s1; border.color: Theme.line1
        RowLayout { id: inner; anchors { fill: parent; leftMargin: 14; rightMargin: 14 } spacing: 12 }
    }

    FileDialog { id: importFile; onAccepted: root.hub.importKeys(selectedFile) }
    FileDialog {
        id: exportFile; fileMode: FileDialog.SaveFile; defaultSuffix: "json"
        onAccepted: root.hub.exportKeys(selectedFile)
    }

    RowLayout {
        Layout.fillWidth: true
        Segmented {
            options: [{label: "Keys", value: "keys"}, {label: "Chat models", value: "models"}]
            current: root.page
            onPicked: function(v) { root.page = v; root.find = ""; search.clear() }
        }
        Item { Layout.fillWidth: true }
        Label { text: "Use for chat (sends messages to these providers)" }
        Toggle {
            accessibleName: "Use these keys for chat"; checked: root.hub.inChat
            onToggled: function(v) { root.hub.setInChat(v) }
        }
    }
    Label { visible: text !== ""; text: root.hub.message; color: Theme.cyan; Layout.fillWidth: true }

    RowLayout {
        visible: root.page === "keys"
        AppButton { text: root.adding ? "Close" : "Add key"; primary: true; onClicked: root.adding = !root.adding }
        AppButton { text: "Export keys"; onClicked: exportFile.open() }
        Label { text: "Export saves your keys as readable text." }
    }

    ColumnLayout {
        visible: root.page === "keys" && root.adding
        Layout.fillWidth: true; spacing: 8
        Segmented {
            options: [{label: "Provider key", value: "key"}, {label: "Key file", value: "file"},
                      {label: "Custom endpoint", value: "custom"}]
            current: root.mode
            onPicked: function(v) { root.mode = v }
        }
        RowLayout {
            visible: root.mode === "key"
            Select {
                accessibleName: "Provider"; placeholder: "Choose provider"; implicitWidth: 230
                options: root.hub.providers.map(function(p) { return {label: p.name, value: p.id} })
                current: root.pid
                onPicked: function(v) { root.pid = v }
            }
            TextBox { id: secret; password: true; placeholder: "Paste API key"; accessibleName: "API key"; Layout.fillWidth: true }
            TextBox { id: note; placeholder: "Label (optional)"; accessibleName: "Label"; implicitWidth: 150 }
            AppButton {
                text: "Save key"
                onClicked: if (root.hub.addKey(root.pid, secret.text, note.text)) { secret.clear(); note.clear() }
            }
        }
        RowLayout {
            visible: root.mode === "file"
            AppButton { text: "Choose file"; onClicked: importFile.open() }
            Label { text: "An exported JSON file, or lines like groq=your_key" }
        }
        GridLayout {
            visible: root.mode === "custom"; columns: 2; Layout.fillWidth: true
            TextBox { id: cName; placeholder: "Name"; accessibleName: "Name"; Layout.fillWidth: true }
            TextBox { id: cUrl; placeholder: "https://host/v1"; accessibleName: "Base URL"; Layout.fillWidth: true }
            TextBox { id: cModel; placeholder: "Model ID"; accessibleName: "Model ID"; Layout.fillWidth: true }
            TextBox { id: cKey; password: true; placeholder: "API key"; accessibleName: "API key"; Layout.fillWidth: true }
            AppButton {
                text: "Save endpoint"
                onClicked: if (root.hub.addCustom(cName.text, cUrl.text, cModel.text, cKey.text)) cKey.clear()
            }
        }
    }

    ColumnLayout {
        visible: root.page === "models"; Layout.fillWidth: true
        Segmented {
            options: [{label: "Balanced", value: "balanced"}, {label: "Smartest", value: "smartest"},
                      {label: "Fastest", value: "fastest"}, {label: "Most reliable", value: "reliable"},
                      {label: "Manual", value: "manual"}]
            current: root.hub.strategy
            onPicked: function(v) { root.hub.setStrategy(v) }
        }
        Label { text: "Monthly free tokens (estimate): " + root.hub.budget + ". Models are tried from top to bottom, up to 5 per message." }
    }

    RowLayout {
        Layout.fillWidth: true
        TextBox {
            id: search; Layout.fillWidth: true; accessibleName: "Search"
            placeholder: root.page === "keys" ? "Search all providers" : "Search models"
            onTextChanged: root.find = text
        }
        AppButton {
            visible: root.page === "keys"
            text: root.showAll ? "Show my keys" : "Show all providers"
            onClicked: root.showAll = !root.showAll
        }
    }

    ListView {
        id: list
        Layout.fillWidth: true; Layout.preferredHeight: 420
        clip: true; spacing: 6; reuseItems: false
        ScrollBar.vertical: ScrollBar {}
        model: root.page === "keys"
            ? root.hub.providers.filter(function(p) { return root.matches(p.name) && (p.hasKey || root.showAll || root.find !== "") })
            : root.hub.models.filter(function(m) { return root.matches(m.name + " " + m.provider) })
        delegate: Line {
            width: list.width - 10
            readonly property bool isKey: root.page === "keys"
            Toggle {
                visible: !isKey || modelData.hasKey === true
                checked: modelData.on === true; accessibleName: modelData.name
                onToggled: function(v) { isKey ? root.hub.setProviderOn(modelData.id, v) : root.hub.setModelOn(modelData.key, v) }
            }
            Label { text: modelData.name; color: Theme.t1; font.pixelSize: 14; Layout.fillWidth: true }
            Label {
                text: isKey
                    ? (modelData.hasKey ? modelData.hint + "  " + modelData.label : modelData.count + " models")
                    : modelData.provider
                Layout.maximumWidth: 200
            }
            Label { visible: !isKey; text: modelData.budget ? modelData.budget + " tokens/mo" : "" }
            Label { visible: !isKey; text: modelData.context ? Math.round(modelData.context / 1000) + "K context" : "" }
            Label {
                visible: !isKey; text: modelData.status || ""
                color: modelData.status === "working" ? Theme.ok : modelData.status === "failed" ? Theme.err : Theme.t3
            }
            AppButton { visible: !isKey && root.hub.strategy === "manual"; text: "Up"; onClicked: root.hub.move(modelData.key, -1) }
            AppButton { visible: !isKey && root.hub.strategy === "manual"; text: "Down"; onClicked: root.hub.move(modelData.key, 1) }
            AppButton {
                visible: isKey
                text: modelData.hasKey ? "Remove" : "Add key"; danger: modelData.hasKey === true
                onClicked: {
                    if (modelData.hasKey) root.hub.removeKey(modelData.id)
                    else { root.pid = modelData.id; root.mode = "key"; root.adding = true }
                }
            }
        }
        Label {
            visible: list.count === 0; anchors.centerIn: parent
            text: root.page === "keys" ? "No keys yet. Use Add key, or search for a provider." : "Add a key to see its chat models."
        }
    }
}
