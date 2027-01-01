import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

Controls.ScrollView {
    id: hub
    objectName: "toolHub"
    signal openTab(string tab)
    signal navigate(string page)
    contentWidth: availableWidth
    clip: true
    component GroupTitle: Text {
        Layout.topMargin: 10
        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 15
    }
    component Tile: Controls.ItemDelegate {
        id: tile
        property string detail
        property string glyph: "tools"
        Layout.fillWidth: true; Layout.preferredWidth: 1
        implicitHeight: 91
        padding: 17
        Accessible.name: text + ". " + detail
        background: Rectangle {
            radius: 16; color: tile.hovered ? Theme.s2 : Theme.s1
            border.color: tile.visualFocus || tile.hovered ? Theme.cyan : Theme.card
        }
        contentItem: RowLayout {
            spacing: 14
            Icon { name: tile.glyph; color: Theme.cyan; size: 22 }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 5
                Text { text: tile.text; color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 17; font.bold: true }
                Text { Layout.fillWidth: true; text: tile.detail; color: Theme.t2; font.pixelSize: 13; wrapMode: Text.Wrap }
            }
        }
    }
    ColumnLayout {
        width: hub.availableWidth-64
        x: 32; spacing: 14
        Text { text: "Tools"; color: Theme.t1; font.family: Theme.fontDisplay; font.bold: true; font.pixelSize: 32; Layout.topMargin: Theme.pageTop+10 }
        GroupTitle { text: "Everyday" }
        GridLayout {
            columns: 2; Layout.fillWidth: true; columnSpacing: 12; rowSpacing: 12
            Tile { text: "Quick actions"; detail: "Mail, calendar, browser and PC health"; glyph: "home"; onClicked: DesktopTools.showPanel() }
            Tile { text: "Tasks & reminders"; detail: "Plan your day and set reminders"; glyph: "check"; onClicked: hub.openTab("tasks") }
            Tile { text: "Inspect"; detail: "Ask about a document or screenshot"; glyph: "square"; onClicked: hub.openTab("inspect") }
            Tile { text: "Desktop"; detail: "Manage files, apps and windows"; onClicked: hub.openTab("desktop") }
            Tile { text: "Memory"; detail: "Review what Nina remembers"; glyph: "history"; onClicked: hub.navigate("memory") }
            Tile { text: "Knowledge"; detail: "Search local documents"; glyph: "chat"; onClicked: hub.openTab("knowledge") }
        }
        AppButton { id: advanced; property bool expanded: false; text: expanded ? "Hide developer tools" : "Developer & research tools"; outline: true; onClicked: expanded=!expanded }
        GridLayout {
            visible: advanced.expanded; columns: 2; Layout.fillWidth: true; rowSpacing: 12; columnSpacing: 12
            Tile { text: "Developer"; detail: "Review Python or explore GitHub"; onClicked: hub.openTab("developer") }
            Tile { text: "Patch"; detail: "Inspect proposed changes"; onClicked: hub.openTab("patch") }
            Tile { text: "Evolution"; detail: "Test a capability"; onClicked: hub.openTab("evolution") }
            Tile { text: "Project"; detail: "Review project changes"; onClicked: hub.openTab("project") }
            Tile { text: "Research evidence"; detail: "Explore experiments and results"; glyph: "graph"; onClicked: hub.navigate("spsResearch") }
        }
        Item { implicitHeight: 20 }
    }
}
