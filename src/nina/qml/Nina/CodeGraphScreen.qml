import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    property bool treeMode: !CodeGraph.revisionLabel
    property bool inspecting: false

    function inspectModule(key) {
        CodeGraph.inspect(key)
        inspecting = true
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
            Layout.preferredHeight: 94
            radius: 20
            border.color: Theme.line2
            gradient: Gradient {
                GradientStop { position: 0; color: "#173149" }
                GradientStop { position: 1; color: "#131f32" }
            }
            RowLayout {
                anchors.fill: parent
                anchors.margins: 14
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Heading { text: CodeGraph.revisionLabel ? "Retained Code Graph" : "Code Graph"; font.pixelSize: 28 }
                    Caption {
                        Layout.fillWidth: true
                        text: CodeGraph.moduleCount + " modules  •  " + CodeGraph.edgeCount
                              + " internal dependencies  •  " + CodeGraph.issueCount + " parse issues" + (CodeGraph.revisionLabel ? " · " + CodeGraph.revisionLabel.slice(0,12) : "")
                    }
                }
                AppButton {
                    visible: !CodeGraph.revisionLabel
                    text: root.treeMode ? "All files" : "SPS tree"
                    onClicked: {
                        root.treeMode = !root.treeMode
                        root.inspecting = false
                        filter.clear()
                    }
                }
                AppButton { visible: !CodeGraph.revisionLabel; text: "Refresh index"; onClicked: CodeGraph.refresh() }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: Theme.s1
                radius: 16
                border.color: Theme.line1
                ComponentMap {
                    anchors.fill: parent
                    anchors.margins: 14
                    visible: root.treeMode
                    onInspect: function(key) { root.inspectModule(key) }
                    onExpandedChanged: root.inspecting = false
                }
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    visible: !root.treeMode
                    spacing: 10
                    TextBox {
                        id: filter
                        Layout.fillWidth: true
                        placeholder: "Filter by module name"
                        accessibleName: placeholder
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
                            text: (CodeGraph.moduleStatuses[modelData] && CodeGraph.moduleStatuses[modelData] !== "unchanged" ? "[" + CodeGraph.moduleStatuses[modelData] + "] " : "") + modelData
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
                visible: root.inspecting
                Layout.preferredWidth: Math.min(390, root.width * 0.41)
                Layout.fillHeight: true
                color: Theme.s1
                radius: 16
                border.color: Theme.line1
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    RowLayout {
                        Layout.fillWidth: true
                        Heading {
                            Layout.fillWidth: true
                            text: root.details.title || root.details.name || "Module"
                            wrapMode: Text.WrapAnywhere
                        }
                        AppButton {
                            text: "Close"
                            implicitHeight: 34
                            onClicked: root.inspecting = false
                        }
                    }
                    Flickable {
                        id: pane
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        contentHeight: moduleDetails.height
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar {}
                        Column {
                            id: moduleDetails
                            width: parent.width - 6
                            spacing: 10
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
                            Caption { visible: !!root.details.changeStatus; text: "Change: " + (root.details.changeStatus || ""); color: Theme.cyan }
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
