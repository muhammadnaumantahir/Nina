import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    property string text: ""
    property string strong: ""
    property string icon: ""
    property color dot: "transparent"
    property bool showDot: icon === ""
    default property alias extra: row.data
    implicitHeight: 34
    implicitWidth: row.implicitWidth + 28
    radius: 17
    color: Qt.rgba(1, 1, 1, 0.035)
    border.color: Theme.line1

    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 8
        Rectangle { visible: root.showDot; width: 7; height: 7; radius: 3.5; color: root.dot }
        Icon { visible: root.icon !== ""; name: root.icon; size: 15; color: Theme.t2 }
        Text {
            visible: root.strong !== ""
            text: root.strong
            color: Theme.t1
            font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Medium
        }
        Text {
            visible: root.text !== ""
            text: root.text
            color: Theme.t2
            font.family: Theme.fontUi; font.pixelSize: 13
        }
    }
}
