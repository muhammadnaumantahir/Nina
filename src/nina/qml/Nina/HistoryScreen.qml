import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// All chats: saved conversations grouped by day, with search and bulk delete.
Item {
    id: root
    signal openConversation(int convId)
    // "" | "selected" | "all": which delete the inline confirmation is asking about
    property string confirm: ""
    readonly property bool selecting: History.selectMode
    readonly property real colWidth: Math.max(0, Math.min(width - (width < 850 ? 32 : 112), 960))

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
        anchors { top: parent.top; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; topMargin: Theme.pageTop; bottomMargin: 27 }
        width: root.colWidth
        spacing: 16

        // ---- header ------------------------------------------------------
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Text {
                text: "All chats"
                color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 22; font.weight: Font.DemiBold
            }
            Text {
                visible: root.selecting
                text: History.selectedCount + " selected"
                color: Theme.cyan; font.family: Theme.fontUi; font.pixelSize: 13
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
                text: "Select"; implicitHeight: 44
                enabled: History.visibleCount > 0; opacity: enabled ? 1 : 0.45
                onClicked: History.setSelectMode(true)
            }
            AppButton {
                visible: root.confirm === "" && root.selecting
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
            implicitHeight: 45
            radius: 12
            color: Theme.s1
            border.color: search.activeFocus ? Qt.rgba(0.21, 0.81, 0.93, 0.6) : Theme.card
            RowLayout {
                anchors { fill: parent; leftMargin: 16; rightMargin: 8 }
                spacing: 10
                TextField {
                    id: search
                    Layout.fillWidth: true
                    leftPadding: 0
                    placeholderText: "Search chats"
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
            spacing: 18
            model: History.entries
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: Bar {}
            section.property: "section"
            section.criteria: ViewSection.FullString
            section.delegate: Item {
                width: ListView.view.width
                height: 44
                Text {
                    anchors { left: parent.left; bottom: parent.bottom; bottomMargin: 17 }
                    text: section
                    color: Theme.t3
                    font.family: Theme.fontUi; font.pixelSize: 12
                }
            }
            delegate: Rectangle {
                id: row
                width: ListView.view.width
                height: 71
                radius: 14
                color: model.selected ? Qt.rgba(0.21, 0.81, 0.93, 0.10) : (mouse.containsMouse ? Theme.s2 : Theme.s1)
                border.color: model.selected || activeFocus ? Theme.cyan : Theme.card
                Behavior on color { ColorAnimation { duration: Theme.durHover } }
                RowLayout {
                    anchors { fill: parent; leftMargin: 20; rightMargin: 20 }
                    spacing: 14
                    Check { visible: root.selecting; on: model.selected }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            text: model.title; elide: Text.ElideRight
                            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 15; font.weight: Font.DemiBold
                        }
                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.PlainText
                            text: model.preview !== "" ? model.preview : "No messages yet"
                            elide: Text.ElideRight; maximumLineCount: 1
                            color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13
                        }
                    }
                    Text {
                        Layout.alignment: Qt.AlignTop; Layout.topMargin: 14
                        text: model.messageCount + (model.messageCount === 1 ? " message" : " messages")
                        color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 13
                    }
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
                    text: History.query !== "" ? "No matches" : "No chats yet"
                    color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 24; font.weight: Font.Light
                }
                Text {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    text: History.query !== "" ? "Nothing matches “" + History.query + "”. Try a different word."
                        : "Your chats with Nina are saved here."
                    color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 14; lineHeight: 1.45
                }
            }
        }
    }
}
