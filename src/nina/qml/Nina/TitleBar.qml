import QtQuick
import QtQuick.Layouts

// Drag area and window controls for the frameless window (Windows uses its native frame).
Item {
    id: root
    property var win
    property bool nativeFrame: false
    height: Theme.topBarHeight

    DragHandler {
        enabled: !root.nativeFrame
        target: null
        onActiveChanged: if (active && root.win) root.win.startSystemMove()
    }
    TapHandler { enabled: !root.nativeFrame; acceptedButtons: Qt.LeftButton; onDoubleTapped: if (root.win) root.win.visibility === Window.Maximized ? root.win.showNormal() : root.win.showMaximized() }

    RowLayout {
        anchors.right: parent.right; anchors.rightMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        spacing: 6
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
