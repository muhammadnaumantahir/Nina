import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// History: every saved conversation grouped by day, with search and bulk delete (design spec, screen 06).
Item {
    id: root
    signal openConversation(int convId)
    // "" | "selected" | "all": which delete the inline confirmation is asking about
    property string confirm: ""
    readonly property bool selecting: History.selectMode
    readonly property real colWidth: Math.min(width - 64, 880)

    component Bar: ScrollBar {
        id: sb
        background: null
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: sb.pressed ? Theme.t3 : Theme.s3; opacity: sb.size < 1 ? 1 : 0 }
    }
    component Check: Rectangle {
        property bool on: false
        width: 22; height: 22; radius: 7
        color: on ? Theme.cyan : "transparent"
        border.color: on ? Theme.cyan : Theme.line3
        Behavior on color { ColorAnimation { duration: Theme.durHover } }
        Icon { anchors.centerIn: parent; visible: parent.on; name: "check"; size: 14; strokeWidth: 2.2; color: "#04232B" }
    }

    Connections {
        target: History
        function onSelectModeChanged() { root.confirm = "" }
        function onEntriesChanged() { if (History.totalCount === 0) root.confirm = "" }
    }
    Connections {
        target: History
        function onSelectionChanged() { if (History.selectedCount === 0 && root.confirm === "selected") root.confirm = "" }
    }

    ColumnLayout {
        anchors { top: parent.top; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; topMargin: 8; bottomMargin: 16 }
        width: root.colWidth
        spacing: 16

        // ---- header ------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            ColumnLayout {
                spacing: 3
                Text {
                    text: "History"
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 28
                }
                Text {
                    text: root.selecting ? History.selectedCount + " selected"
                        : History.query !== "" ? History.visibleCount + " of " + History.totalCount + " conversations"
                        : History.totalCount + (History.totalCount === 1 ? " conversation" : " conversations")
                    color: root.selecting ? Theme.cyan : Theme.t3
                    font.family: Theme.fontUi; font.pixelSize: 13
                }
            }

            Item { Layout.fillWidth: true }  // pushes the actions to the right edge

            // confirmation replaces the actions
            Text {
                visible: root.confirm !== ""
                text: root.confirm === "all" ? "Delete all " + History.totalCount + " conversations?"
                    : "Delete " + History.selectedCount + (History.selectedCount === 1 ? " conversation?" : " conversations?")
                color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 13
            }
            AppButton { visible: root.confirm !== ""; text: "Cancel"; implicitHeight: 38; onClicked: root.confirm = "" }
            AppButton {
                visible: root.confirm !== ""; text: "Delete"; icon: "trash"; danger: true; implicitHeight: 38
                onClicked: { if (root.confirm === "all") History.deleteAll(); else History.deleteSelected(); root.confirm = "" }
            }

            // normal mode
            AppButton {
                visible: root.confirm === "" && !root.selecting
                text: "Select"; icon: "check"; implicitHeight: 38
                enabled: History.visibleCount > 0; opacity: enabled ? 1 : 0.45
                onClicked: History.setSelectMode(true)
            }
            AppButton {
                visible: root.confirm === "" && !root.selecting
                text: "Clear all"; icon: "trash"; danger: true; implicitHeight: 38
                enabled: History.totalCount > 0; opacity: enabled ? 1 : 0.45
                onClicked: root.confirm = "all"
            }

            // select mode
            AppButton {
                visible: root.confirm === "" && root.selecting
                text: History.allSelected ? "Deselect all" : "Select all"; implicitHeight: 38
                onClicked: History.selectAll()
            }
            AppButton {
                visible: root.confirm === "" && root.selecting
                text: "Delete"; icon: "trash"; danger: true; implicitHeight: 38
                enabled: History.selectedCount > 0; opacity: enabled ? 1 : 0.45
                onClicked: root.confirm = "selected"
            }
            AppButton {
                visible: root.confirm === "" && root.selecting
                text: "Done"; primary: true; implicitHeight: 38
                onClicked: History.setSelectMode(false)
            }
        }

        // ---- search ------------------------------------------------------
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 44
            radius: 22
            color: Theme.input
            border.color: search.activeFocus ? Qt.rgba(0.18, 0.88, 0.96, 0.55) : Theme.line2
            RowLayout {
                anchors { fill: parent; leftMargin: 16; rightMargin: 8 }
                spacing: 10
                Icon { name: "search"; size: 18; color: Theme.t3 }
                TextField {
                    id: search
                    Layout.fillWidth: true
                    placeholderText: "Search titles and messages"
                    placeholderTextColor: Theme.t3
                    color: Theme.t1
                    font.family: Theme.fontUi; font.pixelSize: 14
                    background: null
                    selectByMouse: true
                    text: History.query
                    onTextEdited: History.query = text
                    Accessible.name: "Search history"
                }
                Rectangle {
                    visible: search.text.length > 0
                    width: 28; height: 28; radius: 14
                    color: clr.containsMouse ? Theme.s3 : "transparent"
                    Icon { anchors.centerIn: parent; name: "x"; size: 14; color: Theme.t2 }
                    MouseArea { id: clr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { History.query = ""; search.text = "" } }
                    Accessible.role: Accessible.Button
                    Accessible.name: "Clear search"
                }
            }
        }

        // ---- grouped list ------------------------------------------------
        ListView {
            id: list
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true
            spacing: 4
            model: History.entries
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Bar {}
            section.property: "section"
            section.criteria: ViewSection.FullString
            section.delegate: Item {
                width: ListView.view.width
                height: 40
                Text {
                    anchors { left: parent.left; leftMargin: 6; bottom: parent.bottom; bottomMargin: 6 }
                    text: section
                    color: Theme.t3
                    font.family: Theme.fontUi; font.pixelSize: 11; font.weight: Font.DemiBold; font.letterSpacing: 1.2
                    font.capitalization: Font.AllUppercase
                }
            }
            delegate: Rectangle {
                id: row
                width: ListView.view.width
                height: 68
                radius: Theme.radiusControl
                color: model.selected ? Qt.rgba(0.18, 0.88, 0.96, 0.08) : (mouse.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
                border.color: model.selected ? Qt.rgba(0.18, 0.88, 0.96, 0.30) : "transparent"
                Behavior on color { ColorAnimation { duration: Theme.durHover } }
                RowLayout {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 16 }
                    spacing: 14
                    Check { visible: root.selecting; on: model.selected }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Text {
                            Layout.fillWidth: true
                            text: model.title; elide: Text.ElideRight
                            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.DemiBold
                        }
                        Text {
                            Layout.fillWidth: true
                            text: model.preview !== "" ? model.preview : "No messages yet"
                            elide: Text.ElideRight; maximumLineCount: 1
                            color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13
                        }
                    }
                    ColumnLayout {
                        spacing: 4
                        Text { Layout.alignment: Qt.AlignRight; text: model.time; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 12 }
                        Text {
                            Layout.alignment: Qt.AlignRight
                            text: model.messageCount + (model.messageCount === 1 ? " message" : " messages")
                            color: Theme.t4; font.family: Theme.fontUi; font.pixelSize: 11
                        }
                    }
                    Icon { visible: !root.selecting; name: "right"; size: 16; color: mouse.containsMouse ? Theme.t2 : Theme.t4 }
                }
                MouseArea {
                    id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: root.selecting ? History.toggleSelected(model.convId) : root.openConversation(model.convId)
                }
                activeFocusOnTab: true
                Keys.onReturnPressed: root.selecting ? History.toggleSelected(model.convId) : root.openConversation(model.convId)
                Keys.onSpacePressed: if (root.selecting) History.toggleSelected(model.convId)
                Accessible.role: root.selecting ? Accessible.CheckBox : Accessible.ListItem
                Accessible.name: model.title + ", " + model.time
                Accessible.checked: model.selected
            }

            Column {
                visible: list.count === 0
                anchors.centerIn: parent
                width: Math.min(parent.width - 40, 380)
                spacing: 8
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                    text: History.query !== "" ? "No matches" : "Nothing here yet"
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 24; font.weight: Font.Light
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    text: History.query !== "" ? "Nothing matches “" + History.query + "”. Try a different word."
                        : "Conversations you have with Nina are saved here, grouped by day."
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14; lineHeight: 1.45
                }
            }
        }
    }
}
