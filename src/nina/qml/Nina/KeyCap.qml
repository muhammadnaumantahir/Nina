import QtQuick

Rectangle {
    property alias text: label.text
    implicitWidth: Math.max(28, label.implicitWidth + 18)
    implicitHeight: 26
    radius: 7
    color: Theme.s2
    border.color: Theme.line2
    Text {
        id: label
        anchors.centerIn: parent
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }
}
