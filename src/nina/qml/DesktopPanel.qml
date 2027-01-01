import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: panel
    title: "Nina · Desktop tools"
    flags: Qt.Window | Qt.WindowStaysOnTopHint
    width: 560
    height: 580
    minimumWidth: 520
    minimumHeight: 440
    color: "#081321"
    palette.button: "#152B40"
    palette.buttonText: "#ECF6FF"
    palette.highlight: "#36EBFF"
    palette.highlightedText: "#041723"
    palette.text: "#ECF6FF"
    palette.placeholderText: "#9EACC1"
    palette.base: "#0E1D2E"
    palette.windowText: "#ECF6FF"
    property var tools
    property var assistant
    property var stateData: tools.view
    readonly property bool extendedTools: tools && tools.options !== undefined
    property bool preferences: false
    property bool showHelp: false
    readonly property bool shortcuts: !!stateData.helpVisible && !stateData.pending && !stateData.busy && !preferences
    component PanelButton: Button {
        id: action
        implicitHeight: 38
        leftPadding: 14; rightPadding: 14
        background: Rectangle {
            radius: 10
            color: action.highlighted ? "#36EBFF" : action.hovered ? "#1F435C" : "#102438"
            border.color: action.visualFocus ? "#36EBFF" : "#244056"
        }
        contentItem: Text {
            text: action.text; color: action.highlighted ? "#031827" : action.enabled ? "#E6F0FF" : "#8B99AC"
            font.pixelSize: 13; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        }
    }
    property var host: null
    property bool useHost: false
    readonly property bool embedded: !!host && host.visible
    function dismiss() {
        if (!embedded && (stateData.pending || stateData.busy || tools.hasNext)) tools.stop()
        preferences = false
        if (embedded) host.close()
        else hide()
    }
    onClosing: { preferences = false; tools.stop() }
    Connections {
        target: panel.tools
        function onShowPanel() {
            panel.preferences = false
            panel.showHelp = false
            if (panel.host && (panel.useHost || panel.embedded)) {
                panel.hide()
                panel.host.open()
                return
            }
            panel.showNormal()
            panel.raise()
            panel.requestActivate()
        }
    }
    Shortcut { sequence: "Escape"; enabled: panel.visible; onActivated: panel.dismiss() }
    ColumnLayout {
        parent: panel.embedded ? panel.host.contentItem : panel.contentItem
        anchors.fill: parent
        anchors.margins: 18
        spacing: 12
        RowLayout {
            Label {
                text: panel.preferences ? "Permissions & desktop" : stateData.pending ? "Review action" : panel.shortcuts ? "Quick actions" : "Result"
                font.pixelSize: 20
                font.bold: true
                color: "#e8f1ff"
                Layout.fillWidth: true
            }
            Label { text: panel.assistant.state; color: "#7dded4" }
            PanelButton { text: "Close"; visible: panel.embedded && !stateData.pending && !stateData.busy; onClicked: panel.dismiss() }
            BusyIndicator { running: stateData.busy; implicitWidth: 24; implicitHeight: 24 }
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
                Label { text: "Tool permissions · approval still required"; color: "#36EBFF"; padding: 10 }
                TextField { id: filter; width: parent.width-16; placeholderText: "Find a permission"; Accessible.name: placeholderText }
                Repeater {
                    model: panel.extendedTools && panel.preferences ? Object.keys(panel.tools.options.allowed).filter(k=>k.replace(/_/g," ").includes(filter.text.toLowerCase().trim())) : []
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
        ColumnLayout {
            visible: panel.shortcuts && !panel.showHelp
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
            GridLayout {
                Layout.fillWidth: true; columns: 2; rowSpacing: 10; columnSpacing: 10
                Repeater {
                    model: [["Morning brief","morning brief"], ["List apps","list apps"],
                            ["Unread mail","check gmail"], ["Calendar","check calendar"],
                            ["Browser tabs","browser tabs"], ["Open windows","pilot windows"]]
                    PanelButton {
                        required property var modelData
                        Layout.fillWidth: true; implicitHeight: 52
                        text: modelData[0]
                        onClicked: panel.tools.route(modelData[1])
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }
        ScrollView {
            visible: !panel.preferences && (!panel.shortcuts || panel.showHelp)
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            TextArea {
                padding: 16
                readOnly: true
                textFormat: TextEdit.PlainText
                text: stateData.note
                wrapMode: TextEdit.Wrap
                selectByMouse: true
                color: "#dce6f5"
                font.pixelSize: 15
                background: Rectangle { radius: 10; color: "#0E1D2E" }
            }
        }
        RowLayout {
            visible: !panel.preferences && panel.extendedTools && !stateData.pending && !stateData.busy
            PanelButton { visible: panel.shortcuts; text: panel.showHelp ? "Back" : "Help"; onClicked: panel.showHelp=!panel.showHelp }
            PanelButton { visible: !panel.shortcuts && !panel.tools.hasNext; text: "Summary"; onClicked: panel.tools.route("summarize results") }
        }
        RowLayout {
            visible: !panel.preferences && !stateData.pending && !stateData.busy && (!panel.embedded || panel.shortcuts)
            TextField {
                id: entry
                Layout.fillWidth: true
                placeholderText: "Enter a command…"
                maximumLength: 500
                enabled: !stateData.busy
                onAccepted: if (review.enabled) review.clicked()
            }
            PanelButton {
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
            visible: !panel.preferences
            PanelButton { visible: stateData.pending || stateData.busy || !!panel.tools.hasNext; text: stateData.pending ? "Cancel" : "Stop"; onClicked: panel.dismiss() }
            PanelButton {
                visible: !panel.embedded && !stateData.pending && !stateData.busy
                text: panel.assistant.state === "speaking" ? "Interrupt" : "Mic"
                enabled: !panel.assistant.voicePreviewOnly
                onClicked: panel.assistant.toggleMicrophone()
            }
            Item { Layout.fillWidth: true }
            PanelButton {
                text: "Next step"
                visible: panel.extendedTools && panel.tools.hasNext && !panel.preferences
                onClicked: panel.tools.nextStep()
            }
            PanelButton {
                text: "Approve once"
                highlighted: true
                visible: stateData.pending && !panel.preferences
                onClicked: panel.tools.approve()
            }
        }
    }
}
