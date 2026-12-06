import QtQuick
import QtQuick.Layouts

Item {
    property string title: ""
    property string note: "This screen is part of the next development step."
    ColumnLayout {
        anchors.centerIn: parent
        spacing: 14
        Text { Layout.alignment: Qt.AlignHCenter; text: title; color: Theme.t1; font.family: Theme.fontDisplay; font.pixelSize: 34; font.weight: Font.Normal }
        Text { Layout.alignment: Qt.AlignHCenter; text: note; color: Theme.t3; font.family: Theme.fontUi; font.pixelSize: 15 }
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: lbl.implicitWidth + 24; implicitHeight: 26; radius: 13
            color: Qt.rgba(0.6, 0.53, 1, 0.14)
            Text { id: lbl; anchors.centerIn: parent; text: "Planned"; color: Theme.violet; font.family: Theme.fontUi; font.pixelSize: 12; font.weight: Font.DemiBold }
        }
    }
}
