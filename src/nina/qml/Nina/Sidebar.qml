import QtQuick
import QtQuick.Layouts

// New chat, Nina Core, recent chats and Settings.
Rectangle {
    id: root
    objectName: "sidebar"
    property string page: "home"
    property bool compact: false
    signal navigate(string page)
    signal newChat()
    signal openChat(int convId)
    width: compact ? Theme.sidebarCompact : Theme.sidebarWidth
    color: Theme.side
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.card }

    ColumnLayout {
        anchors { fill: parent; margins: 16; topMargin: 17; bottomMargin: 16 }
        spacing: 6

        Text {
            Layout.leftMargin: 14; Layout.bottomMargin: 9
            textFormat: Text.StyledText
            text: "<font color='" + Theme.cyan + "'>N</font>ina"
            color: Theme.t1
            font.family: Theme.fontUi; font.pixelSize: 24; font.weight: Font.Bold
            Accessible.name: "Nina"
        }
        AppButton {
            objectName: "sidebarNewChat"
            Layout.fillWidth: true
            outline: true; border.color: Theme.cyan
            text: "+ New chat"
            enabled: Assistant.state === "idle" || Assistant.state === "error"
            onClicked: root.newChat()
        }
        NavItem { Layout.fillWidth: true; glyph: "history"; label: "All chats"; selected: root.page === "history"; onClicked: root.navigate("history") }
        NavItem { Layout.fillWidth: true; glyph: "mic"; label: "Voice"; selected: root.page === "voice"; onClicked: root.navigate("voice") }
        NavItem { Layout.fillWidth: true; glyph: "tools"; label: "Tools"; selected: root.page === "tools" || root.page === "hub"; onClicked: root.navigate("hub") }
        NavItem { Layout.fillWidth: true; glyph: "graph"; label: "Nina Core"; selected: root.page === "core"; onClicked: root.navigate("core") }
        Text {
            Layout.leftMargin: 15; Layout.topMargin: 10; Layout.bottomMargin: 4
            visible: recent.count > 0; text: "Recent"; color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 12
        }
        ListView {
            objectName: "recentChats"
            id: recent
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(count, 3) * 49 - (count > 0 ? 6 : 0)
            interactive: height < contentHeight
            clip: true
            spacing: 6
            model: Conversations.conversations
            delegate: NavItem {
                width: ListView.view.width
                glyph: "chat"; label: model.title
                selected: root.page === "home" && model.convId === Conversations.currentId
                onClicked: root.openChat(model.convId)
            }
        }


        Item { Layout.fillHeight: true }

        NavItem {
            Layout.fillWidth: true; glyph: "settings"; label: "Settings"
            selected: ["settings", "memory", "spsResearch"].indexOf(root.page) >= 0
            onClicked: root.navigate("settings")
        }
        Rectangle { Layout.fillWidth: true; Layout.topMargin: 2; Layout.bottomMargin: 8; implicitHeight: 1; color: Theme.card }
        Text {
            Layout.fillWidth: true; Layout.leftMargin: 15
            textFormat: Text.PlainText; elide: Text.ElideRight
            text: Assistant.userName + " · " + (!Settings.values["ai.providerId"] ? "Demo preview"
                : Settings.currentProvider.provider_type === "local" ? "Local route" : "API route")
            color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12
        }
    }
}
