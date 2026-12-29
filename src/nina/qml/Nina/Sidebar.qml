import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string page: "home"
    property bool compact: false
    signal navigate(string page)
    width: compact ? Theme.sidebarCompact : Theme.sidebarWidth
    color: "#0C1018"
    Behavior on width { NumberAnimation { duration: Theme.durPanel; easing.type: Easing.InOutCubic } }
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.line1 }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: root.compact ? 8 : 20
        anchors.topMargin: 28
        anchors.bottomMargin: 22
        spacing: 4

        RowLayout {
            Layout.bottomMargin: 30
            Layout.leftMargin: root.compact ? 0 : 10
            Layout.alignment: root.compact ? Qt.AlignHCenter : Qt.AlignLeft
            spacing: 12
            Logo { size: root.compact ? 30 : 38 }
            Text {
                visible: !root.compact
                text: "Nina"
                color: Theme.t1
                font.family: Theme.fontDisplay; font.pixelSize: 26; font.weight: Font.Medium
            }
        }
        Text {
            visible: !root.compact
            Layout.leftMargin: 14; Layout.bottomMargin: 8
            text: "WORKSPACE"; color: Theme.t4
            font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.1
        }
        NavItem { Layout.fillWidth: true; icon: "home"; label: "Chat"; compact: root.compact; selected: root.page === "home"; onClicked: root.navigate("home") }
        NavItem { Layout.fillWidth: true; icon: "chat"; label: "Saved chats"; compact: root.compact; selected: root.page === "conversations"; onClicked: root.navigate("conversations") }
        NavItem { Layout.fillWidth: true; icon: "history"; label: "History"; compact: root.compact; selected: root.page === "history"; onClicked: root.navigate("history") }
        NavItem { Layout.fillWidth: true; icon: "search"; label: "Tools"; compact: root.compact; selected: root.page === "tools"; onClicked: root.navigate("tools") }
        NavItem { Layout.fillWidth: true; icon: "graph"; label: "Nina Core"; compact: root.compact; selected: root.page === "core"; onClicked: root.navigate("core") }
        Item { Layout.preferredHeight: 14 }
        Text {
            visible: !root.compact
            Layout.leftMargin: 14; Layout.bottomMargin: 8
            text: "THESIS TOOLS"; color: Theme.t4
            font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.1
        }
        NavItem { Layout.fillWidth: true; icon: "graph"; label: "SPS Research"; compact: root.compact; selected: root.page === "spsResearch"; onClicked: root.navigate("spsResearch") }
        Item { Layout.preferredHeight: 14 }
        Text {
            visible: !root.compact
            Layout.leftMargin: 14; Layout.bottomMargin: 8
            text: "PREFERENCES"; color: Theme.t4
            font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.1
        }
        NavItem { Layout.fillWidth: true; icon: "settings"; label: "Settings"; compact: root.compact; selected: root.page === "settings"; onClicked: root.navigate("settings") }

        Item { Layout.fillHeight: true }

        Rectangle {  // profile + connection status
            Layout.fillWidth: true
            implicitHeight: 68
            radius: 16
            color: Theme.s1
            border.color: Theme.line1
            visible: !root.compact
            RowLayout {
                anchors.fill: parent; anchors.margins: 14; spacing: 12
                Rectangle {
                    width: 40; height: 40; radius: 20; color: Theme.s2; border.color: Theme.line2
                    Text { anchors.centerIn: parent; text: Assistant.userInitials; color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold }
                }
                ColumnLayout {
                    spacing: 3
                    Text { text: Assistant.userName; color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold }
                    RowLayout {
                        spacing: 7
                        Rectangle { width: 7; height: 7; radius: 3.5; color: Settings.values["ai.providerId"] ? Theme.cyan : Theme.t4 }
                        Text { text: !Settings.values["ai.providerId"] ? "Demo preview" : Settings.currentProvider.provider_type === "local" ? "Local route" : "API route"; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12 }
                    }
                }
            }
        }
    }
}
