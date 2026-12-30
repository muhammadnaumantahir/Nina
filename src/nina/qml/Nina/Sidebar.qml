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
        anchors { fill: parent; margins: 16; topMargin: 28; bottomMargin: 32 }
        spacing: 6

        Text {
            Layout.leftMargin: 14; Layout.bottomMargin: 20
            textFormat: Text.StyledText
            text: "<font color='" + Theme.cyan + "'>N</font>ina"
            color: Theme.t1
            font.family: Theme.fontUi; font.pixelSize: 24; font.weight: Font.Bold
            Accessible.name: "Nina"
        }
        AppButton {
            objectName: "sidebarNewChat"
            Layout.fillWidth: true
            primary: true
            text: "+ New chat"
            enabled: Assistant.state === "idle" || Assistant.state === "error"
            onClicked: root.newChat()
        }
        NavItem { Layout.fillWidth: true; Layout.topMargin: 6; label: "Nina Core"; selected: root.page === "core"; onClicked: root.navigate("core") }
        Text {
            Layout.leftMargin: 15; Layout.topMargin: 18; Layout.bottomMargin: 4
            text: "Recent"; color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 12
        }
        ListView {
            objectName: "recentChats"
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(count, 3) * 49 - (count > 0 ? 6 : 0)
            interactive: false
            clip: true
            spacing: 6
            model: Conversations.conversations
            delegate: NavItem {
                visible: index < 3
                width: ListView.view.width
                label: model.title
                selected: root.page === "home" && model.convId === Conversations.currentId
                onClicked: root.openChat(model.convId)
            }
        }
        NavItem { Layout.fillWidth: true; label: "All chats"; selected: root.page === "history"; onClicked: root.navigate("history") }

        Item { Layout.fillHeight: true }

        NavItem {
            Layout.fillWidth: true; label: "Settings"
            selected: ["settings", "tools", "memory", "spsResearch"].indexOf(root.page) >= 0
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
