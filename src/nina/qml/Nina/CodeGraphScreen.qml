import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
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
                    Heading { text: "Python modules" }
                    TextBox {
                        id: filter
                        Layout.fillWidth: true
                        placeholder: "Filter by module name"
                        accessibleName: "Filter Python modules"
                    }
                    ListView {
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
                            onClicked: CodeGraph.inspect(modelData)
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
                        Caption { width: parent.width; color: Theme.cyan; text: root.details.path || "Select a module" }
                        Heading { width: parent.width; text: root.details.name || "No module selected" }
                        Caption { width: parent.width; text: "Read-only Python source snapshot. Links are static imports, not a record of code changes." }
                        Item { height: 6; width: 1 }
                        Heading { text: "Depends on" }
                        Caption { visible: !root.details.uses || root.details.uses.length === 0; text: "No internal imports found." }
                        Repeater {
                            model: root.details.uses || []
                            AppButton { required property string modelData; text: modelData; width: parent.width; onClicked: CodeGraph.inspect(modelData) }
                        }
                        Heading { text: "Used by" }
                        Caption { visible: !root.details.usedBy || root.details.usedBy.length === 0; text: "No other indexed module imports this one." }
                        Repeater {
                            model: root.details.usedBy || []
                            AppButton { required property string modelData; text: modelData; width: parent.width; onClicked: CodeGraph.inspect(modelData) }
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
