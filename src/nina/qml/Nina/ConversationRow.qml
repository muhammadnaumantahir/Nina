import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string title: ""
    property string preview: ""
    property string when: ""
    property int messageCount: 0
    property bool selected: false
    signal clicked()
    implicitHeight: 74
    radius: Theme.radiusControl
    color: selected ? Theme.s2 : (mouse.containsMouse ? Qt.rgba(1, 1, 1, 0.04) : "transparent")
    border.color: selected ? Theme.line2 : "transparent"
    Behavior on color { ColorAnimation { duration: Theme.durHover } }

    ColumnLayout {
        anchors { fill: parent; leftMargin: 14; rightMargin: 14; topMargin: 11; bottomMargin: 11 }
        spacing: 5
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text {
                Layout.fillWidth: true
                text: root.title; elide: Text.ElideRight
                color: Theme.t1
                font.family: Theme.fontUi; font.pixelSize: 14; font.weight: Font.DemiBold
            }
            Text { text: root.when; color: Theme.t4; font.family: Theme.fontUi; font.pixelSize: 12 }
        }
        Text {
            Layout.fillWidth: true
            text: root.preview !== "" ? root.preview : "No messages yet"
            elide: Text.ElideRight; maximumLineCount: 1
            color: Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 13
        }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.clicked() }
    activeFocusOnTab: true
    Keys.onReturnPressed: clicked()
    Accessible.role: Accessible.ListItem
    Accessible.name: title + ", " + when
    Accessible.onPressAction: clicked()
}
