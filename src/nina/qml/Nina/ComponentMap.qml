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
    readonly property int step: width < 640 ? 24 : 48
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
        Layout.preferredHeight: 34
        radius: 8
        color: Theme.s2
        RowLayout {
            anchors { fill: parent; leftMargin: 68; rightMargin: 16 }
            Text {
                Layout.fillWidth: true
                text: "Nina / SPS"
                color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold
            }
            Text {
                text: map.summary.nodes.length + " layers"
                color: Theme.cyan; font.family: Theme.fontUi; font.pixelSize: 12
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
        spacing: 2
        delegate: Item {
            id: branch
            required property var modelData
            required property int index
            readonly property int level: modelData.depth
            readonly property bool selected: map.current === modelData.name
            readonly property bool open: filter.text.trim() ? !!(map.rows[index + 1] &&
                map.rows[index + 1].depth > level) : map.expanded.includes(modelData.name)
            readonly property int children: modelData.children.length
            width: tree.width - 10
            height: 34

            Rectangle {
                anchors { fill: parent; leftMargin: 20 + branch.level * map.step }
                radius: 8
                color: branch.selected ? Qt.rgba(0.21, 0.81, 0.93, 0.14) : rowButton.hovered ? Theme.s3 : Theme.s2
                border.color: branch.selected || rowButton.visualFocus ? Theme.cyan : Theme.card
                ItemDelegate {
                    id: rowButton
                    objectName: "mapNode." + branch.modelData.name
                    anchors { fill: parent; rightMargin: info.width }
                    Accessible.name: branch.modelData.title
                    background: Item {}
                    leftPadding: 14; rightPadding: 8; topPadding: 0; bottomPadding: 0
                    contentItem: RowLayout {
                        spacing: 8
                        Text {
                            Layout.preferredWidth: 46
                            color: Theme.cyan; font.family: Theme.fontUi; font.pixelSize: 12
                            text: (!branch.children ? "·" : branch.open ? "−" : "+")
                                + (branch.level ? "" : "  " + branch.modelData.title.split(" ")[0])
                        }
                        Text {
                            Layout.fillWidth: true
                            text: branch.modelData.title.replace(/^L\d+\s+/, "")
                            textFormat: Text.PlainText; elide: Text.ElideRight
                            color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold
                        }
                        Text {
                            visible: branch.children > 0
                            color: Theme.cyan; font.family: Theme.fontUi; font.pixelSize: 12
                            text: branch.children + (branch.level ? " sub" : branch.children === 1 ? " component" : " components")
                        }
                    }
                    onClicked: map.navigate(branch.modelData.name)
                }
                ToolButton {
                    id: info
                    anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                    width: 34; height: parent.height
                    Accessible.name: "Inspect " + branch.modelData.title
                    ToolTip.visible: hovered
                    ToolTip.text: "View source and dependencies"
                    contentItem: Text {
                        text: "›"
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        color: info.hovered || info.visualFocus ? Theme.cyan : Theme.t3
                        font.pixelSize: 18
                    }
                    background: Item {}
                    onClicked: {
                        map.current = branch.modelData.name
                        CodeGraph.inspect(map.current)
                        map.inspect(map.current)
                    }
                }
            }
        }
    }
}
