import QtQuick
import QtQuick.Layouts

// Custom title area for the frameless window: breadcrumb, status chips, window controls.
Item {
    id: root
    property var win
    property bool nativeFrame: false
    property string title: "Home"
    property bool wide: width > 1000
    height: Theme.topBarHeight

    DragHandler {
        enabled: !root.nativeFrame
        target: null
        onActiveChanged: if (active && root.win) root.win.startSystemMove()
    }
    TapHandler { enabled: !root.nativeFrame; acceptedButtons: Qt.LeftButton; onDoubleTapped: if (root.win) root.win.visibility === Window.Maximized ? root.win.showNormal() : root.win.showMaximized() }

    Text {
        anchors.left: parent.left; anchors.leftMargin: 40
        anchors.verticalCenter: parent.verticalCenter
        text: root.title
        color: Theme.t1
        font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.Medium; font.letterSpacing: 0.3
    }
    RowLayout {
        anchors.right: parent.right; anchors.rightMargin: 24
        anchors.verticalCenter: parent.verticalCenter
        spacing: 10
        StatusChip {
            showDot: true
            dot: Assistant.state === "error" ? Theme.err : (Settings.values["ai.providerId"] ? Theme.cyan : Theme.t4)
            text: !Settings.values["ai.providerId"] ? "Preview" : Settings.currentProvider.provider_type === "local" ? "Local route" : "API route"
            strong: "AI"
        }
        StatusChip {
            icon: Assistant.muted ? "micoff" : "mic"
            strong: Devices.inputName
            visible: root.wide && !Assistant.voicePreviewOnly
            Row {  // live input level while listening
                visible: Assistant.state === "listening" && !Assistant.muted
                spacing: 3
                Repeater {
                    model: 10
                    Rectangle {
                        width: 5; height: 14; radius: 2
                        anchors.verticalCenter: parent.verticalCenter
                        color: index < Math.round(Assistant.level * 10) ? Theme.cyan : "#222B3C"
                    }
                }
            }
        }
        StatusChip { icon: "speaker"; strong: Devices.outputName; visible: root.wide && !Assistant.voicePreviewOnly }
        Item { width: 4; visible: !root.nativeFrame }
        Rectangle { visible: !root.nativeFrame; width: 1; height: 22; color: Theme.line1 }
        Repeater {
            model: [
                { icon: "minus", action: "min" },
                { icon: "square", action: "max" },
                { icon: "x", action: "close" }
            ]
            Rectangle {
                visible: !root.nativeFrame
                width: 34; height: 30; radius: 8
                color: m.containsMouse ? (modelData.action === "close" ? Qt.rgba(1, 0.42, 0.48, 0.25) : Theme.s2) : "transparent"
                Icon { anchors.centerIn: parent; name: modelData.icon; size: modelData.action === "max" ? 14 : 16; color: Theme.t2 }
                MouseArea {
                    id: m; anchors.fill: parent; hoverEnabled: true
                    onClicked: {
                        if (!root.win) return
                        if (modelData.action === "min") root.win.showMinimized()
                        else if (modelData.action === "max") root.win.visibility === Window.Maximized ? root.win.showNormal() : root.win.showMaximized()
                        else root.win.close()
                    }
                }
                Accessible.role: Accessible.Button
                Accessible.name: modelData.action === "min" ? "Minimize" : modelData.action === "max" ? "Maximize" : "Close"
            }
        }
    }
}
