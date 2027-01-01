import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: panel
    title: "Nina · Desktop tools"
    flags: Qt.Window | Qt.WindowStaysOnTopHint
    width: 480
    height: 510
    minimumWidth: 420
    minimumHeight: 330
    color: "#101622"
    property var tools
    property var assistant
    property var stateData: tools.view
    readonly property bool extendedTools: tools && tools.options !== undefined
    property bool preferences: false
    property bool labOpen: false
    readonly property bool labAvailable: panel.extendedTools && panel.tools.jobs !== undefined
    Timer { interval: 800; repeat: true; running: panel.visible && panel.labOpen; onTriggered: panel.tools.refreshJobs() }

    onClosing: { labOpen = false; preferences = false; tools.stop() }
    Connections {
        target: panel.tools
        function onShowPanel() {
            panel.preferences = false
            panel.labOpen = false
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
            Button { visible: panel.labAvailable; text: panel.labOpen ? "Hide jobs" : "Skill jobs"; onClicked: { panel.preferences=false; panel.labOpen=!panel.labOpen } }
            Button { text: panel.preferences ? "Back" : "Preferences"; visible: panel.extendedTools; onClicked: panel.preferences = !panel.preferences }
            BusyIndicator { running: stateData.busy; implicitWidth: 24; implicitHeight: 24 }
        }
        Rectangle {
            visible: panel.labOpen && !panel.preferences
            Layout.fillWidth: true
            Layout.preferredHeight: 128
            radius: 10
            color: "#162a3e"
            ListView {
                id: jobs
                anchors.fill: parent
                anchors.margins: 8
                clip: true
                model: panel.labAvailable && panel.labOpen ? panel.tools.jobs : []
                Label { visible: jobs.count===0; text: "Queue a skill with build skill name | goal | input | expected"; color:"#cfe8ff"; width:parent.width; wrapMode:Text.Wrap }
                delegate: ItemDelegate {
                    required property var modelData
                    width: jobs.width
                    height: 36
                    contentItem: Label {
                        color: modelData.stage==="active" ? "#70efce" : "#e0eafa"
                        textFormat: Text.PlainText; elide: Text.ElideRight
                        text: "#" + modelData.id + "   " + modelData.name + "   ·   " + modelData.stage + "   ·   " + modelData.goal
                    }
                    onClicked: panel.tools.route("review job "+modelData.id)
                }
            }
        }
        ScrollView {
            visible: panel.preferences
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            Column {
                width: parent.width
                Repeater {
                    model: panel.extendedTools && panel.preferences ? [
                        ["orb","Floating orb"], ["hud","Full screen HUD · Escape to exit"],
                        ["background","Close to system tray"], ["login","Launch at Windows sign-in"],
                        ["hotkey","Global Ctrl+Alt+N"], ["low_power","Low power · reduce motion and sampling"],
                        ["usage_log","Sample foreground app names in memory"]
                    ] : []
                    CheckBox {
                        required property var modelData
                        text: modelData[1]
                        palette.windowText: "#dce6f5"
                        checked: panel.tools.options.flags[modelData[0]]
                        onClicked: panel.tools.option(modelData[0],checked)
                    }
                }
                Label { text: "TOOL PERMISSIONS  ·  ON STILL REQUIRES REVIEW"; color: "#7dded4"; padding: 10 }
                Repeater {
                    model: panel.extendedTools && panel.preferences ? Object.keys(panel.tools.options.allowed) : []
                    CheckBox {
                        required property string modelData
                        text: modelData.replace(/_/g," ")
                        palette.windowText: "#dce6f5"
                        checked: panel.tools.options.allowed[modelData]
                        onClicked: panel.tools.option(modelData,checked)
                    }
                }
            }
        }
        ScrollView {
            visible: !panel.preferences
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
            visible: !panel.preferences && panel.extendedTools && !stateData.pending && !stateData.busy
            Button { text: "Voice ID"; onClicked: panel.tools.route("voice status") }
            Button { text: "Enroll"; onClicked: panel.tools.route("learn my voice") }
            Button { text: "Forget"; onClicked: panel.tools.route("forget my voice") }
            Button { text: "Summary"; onClicked: panel.tools.route("summarize results") }
        }
        RowLayout {
            visible: !panel.preferences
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
            Button { text: "Stop"; onClicked: { panel.tools.stop(); if (panel.assistant.state==="thinking") panel.assistant.cancel() } }
            Button {
                text: panel.assistant.state === "speaking" ? "Interrupt" : "Mic"
                enabled: !panel.assistant.voicePreviewOnly
                onClicked: panel.assistant.toggleMicrophone()
            }
            Item { Layout.fillWidth: true }
            Button {
                text: "Next step"
                visible: panel.extendedTools && panel.tools.hasNext && !panel.preferences
                onClicked: panel.tools.nextStep()
            }
            Button {
                text: "Approve once"
                highlighted: true
                visible: stateData.pending && !panel.preferences
                onClicked: panel.tools.approve()
            }
        }
    }
}
