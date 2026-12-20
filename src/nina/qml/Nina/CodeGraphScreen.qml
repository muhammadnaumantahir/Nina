import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property bool treeMode: true
    property var expanded: []
    property bool overview: true
    readonly property bool showingMap: treeMode && (overview || details.depth !== undefined)
    readonly property var diagram: CodeGraph.diagram(overview ? "" : (details.name || ""))

    function navigate(key) {
        overview = !key
        if (key) {
            CodeGraph.inspect(key)
            const ancestors = diagram.trail.map(node => node.name)
            expanded = expanded.concat(ancestors.filter(name => !expanded.includes(name)))
        } else {
            expanded = []
        }
        filter.clear()
        pane.contentY = 0
        Qt.callLater(function() {
            const rows = CodeGraph.branches("", root.expanded)
            const index = rows.findIndex(row => row.name === key)
            tree.positionViewAtIndex(Math.max(0, index), ListView.Contain)
        })
    }

    function inspectModule(key) {
        overview = false
        CodeGraph.inspect(key)
        pane.contentY = 0
    }

    property var details: CodeGraph.details
    Component.onCompleted: if (CodeGraph.moduleCount === 0) CodeGraph.refresh()

    component Caption: Text {
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: 13
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }

    component Heading: Text {
        color: Theme.t1
        font.family: Theme.fontDisplay
        font.pixelSize: 18
        font.weight: Font.DemiBold
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 26
        anchors.topMargin: 20
        spacing: 16

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 100
            radius: 20
            border.color: Theme.line2
            gradient: Gradient {
                GradientStop { position: 0; color: "#173149" }
                GradientStop { position: 1; color: "#131f32" }
            }
            RowLayout {
                anchors.fill: parent
                anchors.margins: 20
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Heading { text: "Code Graph"; font.pixelSize: 28 }
                    Caption {
                        Layout.fillWidth: true
                        text: CodeGraph.moduleCount + " modules  •  " + CodeGraph.edgeCount
                              + " internal dependencies  •  " + CodeGraph.issueCount + " parse issues"
                    }
                }
                AppButton { text: "Refresh index"; onClicked: CodeGraph.refresh() }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14
            Rectangle {
                Layout.preferredWidth: Math.min(340, root.width * 0.36)
                Layout.fillHeight: true
                color: Theme.s1
                radius: 16
                border.color: Theme.line1
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        Heading { text: root.treeMode ? "SPS layers" : "Modules"; Layout.fillWidth: true }
                        AppButton {
                            text: root.treeMode ? "All files" : "Layer tree"
                            implicitHeight: 34
                            onClicked: { root.treeMode = !root.treeMode; root.overview = root.treeMode; filter.clear(); pane.contentY = 0 }
                        }
                    }
                    TextBox {
                        id: filter
                        Layout.fillWidth: true
                        placeholder: root.treeMode ? "Find a component" : "Filter by module name"
                        accessibleName: "Filter Python modules"
                    }
                    ListView {
                        id: tree
                        objectName: "componentTree"
                        visible: root.treeMode
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: CodeGraph.branches(filter.text, root.expanded)
                        ScrollBar.vertical: ScrollBar {}
                        delegate: ItemDelegate {
                            id: branch
                            required property var modelData
                            width: ListView.view.width
                            height: 41
                            leftPadding: 8 + modelData.depth * 13
                            readonly property bool opened: root.expanded.includes(modelData.name) || !!filter.text.trim()
                            Accessible.name: modelData.title
                            background: Rectangle {
                                radius: 8
                                color: !root.overview && root.details.name === branch.modelData.name ? Theme.s3 : branch.hovered ? Theme.s2 : "transparent"
                            }
                            contentItem: Caption {
                                text: (branch.modelData.children.length ? (branch.opened ? "−  " : "+  ") : "·  ") + branch.modelData.title
                                color: branch.modelData.depth ? Theme.t1 : Theme.cyan
                                elide: Text.ElideRight
                                wrapMode: Text.NoWrap
                            }
                            onClicked: {
                                const key = modelData.name
                                root.inspectModule(key)
                                if (modelData.children.length && !filter.text.trim())
                                    root.expanded = opened ? root.expanded.filter(x => x !== key) : root.expanded.concat([key])
                            }
                        }
                    }
                    ListView {
                        visible: !root.treeMode
                        id: matches
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: Array.from(CodeGraph.modules).filter(function (name) {
                            return name.toLowerCase().indexOf(filter.text.toLowerCase()) !== -1
                        })
                        ScrollBar.vertical: ScrollBar {}
                        delegate: ItemDelegate {
                            id: moduleButton
                            required property string modelData
                            width: ListView.view.width
                            text: modelData
                            highlighted: root.details.name === modelData
                            Accessible.name: "Inspect " + modelData
                            onClicked: root.inspectModule(modelData)
                            contentItem: Caption { text: moduleButton.text; elide: Text.ElideMiddle; wrapMode: Text.NoWrap }
                            background: Rectangle {
                                radius: 8
                                color: parent.highlighted ? Theme.s3 : (parent.hovered ? Theme.s2 : "transparent")
                            }
                        }
                    }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: Theme.s1
                radius: 16
                border.color: Theme.line1
                Flickable {
                    id: pane
                    anchors.fill: parent
                    anchors.margins: 18
                    clip: true
                    contentHeight: moduleDetails.height
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {}
                    Column {
                        id: moduleDetails
                        width: parent.width - 6
                        spacing: 10
                        AppButton {
                            visible: root.treeMode && !root.showingMap
                            text: "All layers"
                            onClicked: root.navigate("")
                        }
                        ComponentMap {
                            visible: root.showingMap
                            width: parent.width
                            diagram: root.diagram
                            onNavigate: function(key) { root.navigate(key) }
                        }
                        Column {
                            visible: !root.overview
                            width: parent.width
                            spacing: 10
                            Heading {
                                visible: !root.showingMap
                                width: parent.width
                                text: root.details.title || root.details.name || "No module selected"
                            }
                            Caption {
                                width: parent.width
                                color: Theme.cyan
                                text: root.details.path || "Select a module"
                                wrapMode: Text.WrapAnywhere
                            }
                            Caption {
                                visible: root.details.depth === 0
                                width: parent.width
                                text: root.details.description || ""
                            }
                            Heading { text: "Depends on" }
                            Caption { visible: !root.details.uses || root.details.uses.length === 0; text: "No internal imports found." }
                            Repeater {
                                model: root.details.uses || []
                                AppButton { required property string modelData; text: modelData.split(".").slice(-2).join("  ›  "); width: parent.width; onClicked: root.inspectModule(modelData) }
                            }
                            Heading { text: "Used by" }
                            Caption { visible: !root.details.usedBy || root.details.usedBy.length === 0; text: "No other indexed module imports this one." }
                            Repeater {
                                model: root.details.usedBy || []
                                AppButton { required property string modelData; text: modelData.split(".").slice(-2).join("  ›  "); width: parent.width; onClicked: root.inspectModule(modelData) }
                            }
                            Heading { text: "Declared symbols" }
                            Caption {
                                width: parent.width
                                text: root.details.symbols && root.details.symbols.length
                                      ? Array.from(root.details.symbols).join("\n") : "No functions or classes declared."
                            }
                        }
                    }
                }
            }
        }
    }
}
