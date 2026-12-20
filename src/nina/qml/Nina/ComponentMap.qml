import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: map
    objectName: "componentMap"
    signal inspect(string key)
    signal navigate(string key)
    property var expanded: []
    property string current: ""
    readonly property var summary: CodeGraph.diagram("")
    readonly property var rows: CodeGraph.branches(filter.text, expanded)
    readonly property int nodeCount: rows.length
    readonly property int step: width < 640 ? 23 : 32
    spacing: 8

    onNavigate: function(key) {
        if (!key) {
            expanded = []
            current = ""
            filter.clear()
            tree.positionViewAtBeginning()
            return
        }
        const node = CodeGraph.diagram(key)
        const offset = tree.contentY
        current = key
        CodeGraph.inspect(key)
        if (!node.nodes.length) {
            map.inspect(key)
            return
        }
        if (filter.text.trim()) {
            expanded = node.trail.map(item => item.name)
            filter.clear()
        } else if (expanded.includes(key)) {
            expanded = expanded.filter(k => k !== key && !k.startsWith(key + "."))
        } else {
            expanded = expanded.concat([key])
        }
        tree.forceLayout()
        tree.contentY = Math.max(0, Math.min(offset, tree.contentHeight - tree.height))
        const index = rows.findIndex(item => item.name === key)
        if (index >= 0) {
            const last = index + (expanded.includes(key) ? node.nodes.length : 0)
            tree.positionViewAtIndex(last, ListView.Contain)
            tree.positionViewAtIndex(index, ListView.Contain)
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        TextBox {
            id: filter
            objectName: "graphSearch"
            Layout.fillWidth: true
            Layout.minimumWidth: 100
            placeholder: "Find a layer or component"
            accessibleName: placeholder
            onTextChanged: tree.positionViewAtBeginning()
        }
        AppButton {
            text: filter.text ? "Clear search" : map.expanded.length ? "Collapse all" : "Expand all"
            implicitHeight: 40
            onClicked: {
                if (filter.text || map.expanded.length) map.navigate("")
                else map.expanded = Array.from(CodeGraph.expandableNames)
            }
        }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 50
        radius: 12
        color: "#112C3D"
        border.color: "#246178"
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 14
            anchors.rightMargin: 14
            spacing: 12
            Icon { name: "graph"; size: 20; color: Theme.cyan }
            Text {
                text: "Nina  /  SPS"
                color: Theme.t1
                font.family: Theme.fontDisplay
                font.pixelSize: 18
                font.weight: Font.DemiBold
                Layout.fillWidth: true
            }
            Text {
                color: Theme.cyan
                font.family: Theme.fontUi
                font.pixelSize: 12
                text: map.summary.nodes.length + " layers  ·  " + (map.summary.total - map.summary.nodes.length)
                      + (map.width < 510 ? " nodes" : " components & subcomponents")
            }
        }
    }

    ListView {
        id: tree
        objectName: "componentTree"
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: map.rows
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        Text {
            anchors.centerIn: parent
            visible: !tree.count
            text: "No matching components"
            color: Theme.t2
            font.family: Theme.fontUi
        }
        delegate: Item {
            id: branch
            required property var modelData
            readonly property int level: modelData.depth
            readonly property int joint: 22 + level * map.step
            readonly property bool selected: map.current === modelData.name
            readonly property bool open: filter.text.trim() ? !!(map.rows[index + 1] &&
                map.rows[index + 1].depth > level) : map.expanded.includes(modelData.name)
            required property int index
            readonly property color accent: level === 0 ? Theme.cyan : level === 1 ? "#B0A1FF" : "#65E5B3"
            width: tree.width - 10
            height: level === 0 ? 46 : 44

            Repeater {
                model: branch.modelData.guides
                Rectangle {
                    required property int index
                    required property bool modelData
                    visible: modelData
                    x: 22 + index * map.step
                    width: 1
                    height: branch.height
                    color: "#385064"
                }
            }
            Rectangle {
                x: branch.joint
                width: 1
                height: branch.modelData.last ? parent.height / 2 : parent.height
                color: "#45667A"
            }
            Rectangle {
                x: branch.joint
                y: parent.height / 2
                width: map.step
                height: 1
                color: "#45667A"
            }
            Rectangle {
                visible: branch.open
                x: branch.joint + map.step
                y: parent.height / 2
                width: 1
                height: parent.height / 2
                color: "#45667A"
            }
            Rectangle {
                x: branch.joint - 3
                y: parent.height / 2 - 3
                width: 7; height: 7; radius: 4
                color: branch.accent
            }
            Rectangle {
                anchors.left: parent.left
                anchors.leftMargin: branch.joint + 15
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                height: parent.height - 5
                radius: 10
                color: branch.selected ? "#20394C" : rowButton.hovered ? Theme.s3
                      : branch.level === 0 ? Theme.s2 : Theme.bg1
                border.color: branch.selected || rowButton.activeFocus ? branch.accent : Theme.line1
                ItemDelegate {
                    id: rowButton
                    objectName: "mapNode." + branch.modelData.name
                    anchors.fill: parent
                    anchors.rightMargin: info.width
                    Accessible.name: branch.modelData.title
                    background: Item {}
                    padding: 10
                    contentItem: RowLayout {
                        spacing: 10
                        Text {
                            color: branch.accent
                            font.pixelSize: 17
                            text: !branch.modelData.children.length ? "·" : branch.open ? "−" : "+"
                        }
                        Text {
                            visible: !branch.level
                            color: Theme.cyan
                            font.family: Theme.fontUi
                            font.weight: Font.DemiBold
                            font.pixelSize: 12
                            Layout.preferredWidth: 28
                            text: branch.modelData.title.split(" ")[0]
                        }
                        Text {
                            Layout.fillWidth: true
                            text: branch.modelData.title.replace(/^L\d+\s+/, "")
                            color: Theme.t1
                            font.family: Theme.fontUi
                            font.pixelSize: branch.level ? 13 : 14
                            font.weight: branch.level ? Font.Medium : Font.DemiBold
                            elide: Text.ElideRight
                        }
                        Text {
                            visible: rowButton.width > 350 && branch.modelData.children.length > 0
                            color: branch.accent
                            font.pixelSize: 12
                            font.family: Theme.fontUi
                            text: branch.modelData.children.length + (branch.level ? " subcomponent" : " component")
                                + (branch.modelData.children.length === 1 ? "" : "s")
                        }
                    }
                    onClicked: map.navigate(branch.modelData.name)
                }
                ToolButton {
                    id: info
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    width: 42; height: parent.height
                    Accessible.name: "Inspect " + branch.modelData.title
                    ToolTip.visible: hovered
                    ToolTip.text: "View source and dependencies"
                    contentItem: Text {
                        text: "›"
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        color: info.hovered || info.activeFocus ? branch.accent : Theme.t2
                        font.pixelSize: 21
                    }
                    background: Rectangle { radius: 9; color: info.hovered ? Theme.s3 : "transparent" }
                    onClicked: {
                        map.current = branch.modelData.name
                        map.inspect(map.current)
                    }
                }
            }
        }
    }
}
