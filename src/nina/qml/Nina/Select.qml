import QtQuick
import QtQuick.Controls

// Dropdown. options: [{ label, value }]. Controlled: bind `current`, handle `picked`.
Item {
    id: root
    property var options: []
    property var current
    property string placeholder: "Select…"
    property string accessibleName: ""
    signal picked(var value)
    implicitWidth: 300
    implicitHeight: 42
    opacity: enabled ? 1 : 0.45

    readonly property string currentLabel: {
        for (var i = 0; i < options.length; i++)
            if (options[i].value === current) return options[i].label
        return ""
    }

    Rectangle {
        anchors.fill: parent
        radius: Theme.radiusControl
        color: mouse.containsMouse ? Theme.s2 : Theme.s1
        border.color: pop.opened || root.activeFocus ? Qt.rgba(0.18, 0.88, 0.96, 0.55) : Theme.line2
        Behavior on color { ColorAnimation { duration: Theme.durHover } }
        Text {
            anchors { left: parent.left; leftMargin: 14; right: chevron.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            text: root.currentLabel !== "" ? root.currentLabel : root.placeholder
            elide: Text.ElideRight
            color: root.currentLabel !== "" ? Theme.t1 : Theme.t3
            font.family: Theme.fontUi; font.pixelSize: 14
        }
        Icon { id: chevron; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } name: "down"; size: 16; color: Theme.t2 }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pop.opened ? pop.close() : pop.open() }
    activeFocusOnTab: true
    Keys.onSpacePressed: pop.open()
    Keys.onReturnPressed: pop.open()
    Accessible.role: Accessible.ComboBox
    Accessible.name: accessibleName + (currentLabel !== "" ? ": " + currentLabel : "")

    Popup {
        id: pop
        y: root.height + 4
        width: root.width
        padding: 6
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle { radius: Theme.radiusControl; color: Theme.s2; border.color: Theme.line2 }
        contentItem: ListView {
            implicitHeight: Math.min(contentHeight, 264)
            clip: true
            model: root.options
            boundsBehavior: Flickable.StopAtBounds
            delegate: Rectangle {
                width: ListView.view.width
                height: 38; radius: 8
                color: item.containsMouse ? Theme.s3 : "transparent"
                Text {
                    anchors { left: parent.left; leftMargin: 10; right: tick.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                    text: modelData.label; elide: Text.ElideRight
                    color: modelData.value === root.current ? Theme.cyan : Theme.t1
                    font.family: Theme.fontUi; font.pixelSize: 14
                }
                Icon { id: tick; visible: modelData.value === root.current; anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } name: "check"; size: 15; color: Theme.cyan }
                MouseArea { id: item; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { root.picked(modelData.value); pop.close() } }
            }
        }
    }
}
