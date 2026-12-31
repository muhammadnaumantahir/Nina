import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: panel
    title: "Nina · Desktop tools"
    flags: Qt.Window | Qt.WindowStaysOnTopHint
    width: 480
    height: 400
    minimumWidth: 360
    minimumHeight: 270
    color: "#101622"
    property var tools
    property var assistant
    property var stateData: tools.view
    onClosing: tools.stop()
    Connections {
        target: panel.tools
        function onShowPanel() {
            panel.showNormal()
            panel.raise()
            panel.requestActivate()
        }
    }
    Shortcut { sequence: "Escape"; onActivated: panel.tools.stop() }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 18
        spacing: 12
        RowLayout {
            Label {
                text: "Desktop tools"
                font.pixelSize: 20
                font.bold: true
                color: "#e8f1ff"
                Layout.fillWidth: true
            }
            Label { text: panel.assistant.state; color: "#7dded4" }
            BusyIndicator { running: stateData.busy; implicitWidth: 24; implicitHeight: 24 }
        }
        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            TextArea {
                readOnly: true
                textFormat: TextEdit.PlainText
                text: stateData.note
                wrapMode: TextEdit.Wrap
                selectByMouse: true
                color: "#dce6f5"
                font.pixelSize: 15
                background: Rectangle { radius: 10; color: "#1a2435" }
            }
        }
        RowLayout {
            TextField {
                id: entry
                Layout.fillWidth: true
                placeholderText: "Enter command or desktop tools for help"
                maximumLength: 500
                enabled: !stateData.busy
                onAccepted: review.clicked()
            }
            Button {
                id: review
                text: "Review"
                enabled: entry.enabled && entry.text.trim().length > 0
                onClicked: {
                    if (!panel.tools.route(entry.text)) panel.tools.route("desktop tools")
                    entry.clear()
                }
            }
        }
        RowLayout {
            Button { text: "Stop"; onClicked: panel.tools.stop() }
            Button {
                text: panel.assistant.state === "speaking" ? "Interrupt" : "Mic"
                enabled: !panel.assistant.voicePreviewOnly
                onClicked: panel.assistant.toggleMicrophone()
            }
            Item { Layout.fillWidth: true }
            Button {
                text: "Approve once"
                highlighted: true
                visible: stateData.pending
                onClicked: panel.tools.approve()
            }
        }
    }
}
