import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Column {
    id: map
    objectName: "componentMap"
    required property var diagram
    signal navigate(string key)
    readonly property int nodeCount: diagram.nodes.length
    readonly property var trail: diagram.trail
    readonly property bool paired: width >= 430 && nodeCount > 1
    readonly property int lanes: paired ? 2 : 1
    readonly property int rows: Math.ceil(nodeCount / lanes)
    readonly property int pitch: !trail.length && paired && Screen.height <= 800 ? 68 : 74
    readonly property color connector: "#417487"
    readonly property color accent: trail.length ? Theme.violet : Theme.cyan
    spacing: 0

    Flow {
        width: parent.width
        visible: map.trail.length > 0
        spacing: 5
        Repeater {
            model: [{name: "", title: "All layers"}].concat(Array.from(map.trail).slice(0, -1))
            ToolButton {
                id: crumb
                required property var modelData
                text: modelData.title + "   ›"
                Accessible.name: modelData.title
                implicitHeight: 32
                contentItem: Text {
                    text: crumb.text
                    color: crumb.hovered || crumb.activeFocus ? Theme.t1 : Theme.cyan
                    font.family: Theme.fontUi
                    font.pixelSize: 12
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle { radius: 6; color: crumb.hovered ? Theme.s3 : "transparent" }
                onClicked: map.navigate(modelData.name)
            }
        }
    }

    Rectangle {
        width: Math.min(parent.width, 330)
        anchors.horizontalCenter: parent.horizontalCenter
        height: 66
        radius: 15
        color: "#112C3D"
        border.color: Theme.cyanDeep
        Column {
            anchors.centerIn: parent
            width: parent.width - 20
            spacing: 4
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                font.family: Theme.fontDisplay
                font.pixelSize: 18
                font.weight: Font.DemiBold
                color: Theme.t1
                text: map.trail.length ? map.trail[map.trail.length - 1].title : "Nina  /  SPS"
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                font.family: Theme.fontUi
                font.pixelSize: 12
                color: Theme.cyan
                text: !map.trail.length ? map.nodeCount + " layers  ·  " +
                      (map.diagram.total - map.nodeCount) + " components & subcomponents"
                    : !map.nodeCount ? "Leaf component"
                    : map.nodeCount + (map.trail.length === 1 ? " component" : " subcomponent")
                      + (map.nodeCount === 1 ? "" : "s")
            }
        }
    }

    Item {
        width: parent.width
        height: map.rows * map.pitch + (map.nodeCount ? 12 : 0)
        Rectangle {
            visible: map.nodeCount > 0
            x: map.paired ? Math.floor(parent.width / 2) : 9
            y: map.paired ? 0 : 8
            width: 2
            height: Math.max(0, parent.height - map.pitch / 2 - y)
            color: map.connector
        }
        Rectangle {
            visible: !map.paired && map.nodeCount > 0
            x: 9; y: 8
            width: parent.width / 2 - 7; height: 2
            color: map.connector
        }
        Rectangle {
            visible: !map.paired && map.nodeCount > 0
            x: parent.width / 2; width: 2; height: 9
            color: map.connector
        }
        Repeater {
            model: map.diagram.nodes
            Item {
                id: branch
                required property int index
                required property var modelData
                readonly property bool onLeft: map.paired && index % 2 === 0
                width: Math.floor(parent.width / map.lanes)
                height: map.pitch
                x: (index % map.lanes) * width
                y: 12 + Math.floor(index / map.lanes) * height
                Rectangle {
                    x: branch.onLeft ? parent.width - 18 : (map.paired ? 0 : 9)
                    y: parent.height / 2 - 1
                    width: 20; height: 2
                    color: map.connector
                }
                Rectangle {
                    x: branch.onLeft ? parent.width - 3 : (map.paired ? -3 : 6)
                    y: parent.height / 2 - 4
                    width: 8; height: 8; radius: 4
                    color: map.accent
                }
                ItemDelegate {
                    id: tile
                    objectName: "mapNode." + branch.modelData.name
                    x: branch.onLeft ? 0 : (map.paired ? 18 : 27)
                    width: parent.width - (map.paired ? 18 : 27)
                    height: parent.height - 10
                    anchors.verticalCenter: parent.verticalCenter
                    padding: 11
                    Accessible.name: branch.modelData.title
                    background: Rectangle {
                        radius: 12
                        color: tile.hovered || tile.activeFocus ? Theme.s3 : Theme.s2
                        border.color: tile.hovered || tile.activeFocus ? map.accent : Theme.line2
                    }
                    contentItem: RowLayout {
                        spacing: 6
                        ColumnLayout {
                            spacing: 2
                            Layout.fillWidth: true
                            Text {
                                Layout.fillWidth: true
                                text: branch.modelData.title
                                font.family: Theme.fontUi
                                font.pixelSize: 13
                                font.weight: Font.DemiBold
                                color: Theme.t1
                                maximumLineCount: 2
                                wrapMode: Text.Wrap
                                elide: Text.ElideRight
                            }
                            Text {
                                color: branch.modelData.count ? map.accent : Theme.t2
                                font.family: Theme.fontUi
                                font.pixelSize: 11
                                text: !branch.modelData.count ? "View source details"
                                    : branch.modelData.count + (branch.modelData.depth ? " subcomponent" : " component")
                                      + (branch.modelData.count === 1 ? "" : "s")
                            }
                        }
                        Text { text: "›"; font.pixelSize: 20; color: map.accent }
                    }
                    onClicked: map.navigate(branch.modelData.name)
                }
            }
        }
    }
}
