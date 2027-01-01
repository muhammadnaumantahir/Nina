import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Nina Core walkthrough: how she changed, what she can do now, and where that lives in code.
Item {
    id: root
    objectName: "ninaCoreScreen"
    property int tab: 0
    property int dayIndex: 0
    property bool showTests: false
    signal back()
    signal workspace()
    signal evidence()
    readonly property var days: SPSResearch.days
    readonly property var day: days.length ? days[Math.min(dayIndex, days.length - 1)] : null
    readonly property var abilities: SPSResearch.abilities

    function show(index) {
        showTests = false
        if (index === 2 && CodeGraph.revisionLabel) SPSResearch.graphSide("live")
        tab = index
    }
    function showInGraph(eventId) {
        SPSResearch.selectEvent(eventId)
        SPSResearch.graphSide("after")
        tab = 2
    }
    Component.onCompleted: {
        SPSResearch.refresh()
        if (CodeGraph.moduleCount === 0 || CodeGraph.revisionLabel) CodeGraph.refresh()
    }

    component Body: Text {
        color: Theme.t1; font.family: Theme.fontUi; font.pixelSize: 15
        textFormat: Text.PlainText; wrapMode: Text.Wrap
    }
    component Muted: Body { color: Theme.t3 }
    component Title: Body { font.pixelSize: 31; font.weight: Font.Bold; Layout.fillWidth: true }
    component Card: Rectangle { radius: 14; color: Theme.s1; border.color: Theme.card }
    component Link: Button {
        id: link
        padding: 6
        font.family: Theme.fontUi; font.pixelSize: 13; font.weight: Font.DemiBold
        Accessible.name: text
        contentItem: Text { text: link.text; font: link.font; color: Theme.cyan; textFormat: Text.PlainText }
        background: Rectangle { radius: 8; color: link.hovered ? Theme.s2 : "transparent"; border.color: link.visualFocus ? Theme.cyan : "transparent" }
    }

    ColumnLayout {
        anchors { fill: parent; leftMargin: 48; rightMargin: 48; topMargin: Theme.pageTop; bottomMargin: 26 }
        spacing: 18

        RowLayout {
            Layout.fillWidth: true
            Link { objectName: "coreBack"; Layout.leftMargin: -6; text: "← Chat"; font.pixelSize: 15; onClicked: root.back() }
            Item { Layout.fillWidth: true }
            Link { objectName: "workspaceLink"; text: "Workspace"; onClicked: root.workspace() }
            Link { text: "Research evidence"; onClicked: root.evidence() }
            Link {
                visible: root.tab === 2 && !CodeGraph.revisionLabel
                text: graph.treeMode ? "All files" : "SPS tree"
                onClicked: graph.toggleFiles()
            }
            Link {
                visible: root.tab === 2
                text: CodeGraph.revisionLabel ? "Back to current code" : "Refresh index"
                onClicked: CodeGraph.refresh()
            }
        }
        RowLayout {
            spacing: 8
            Repeater {
                model: ["1. Evolution", "2. Capabilities", "3. Code Graph", "Text skills"]
                AppButton {
                    required property int index
                    required property string modelData
                    objectName: "coreTab" + index
                    text: modelData
                    primary: root.tab === index
                    outline: true
                    implicitHeight: 47
                    onClicked: root.show(index)
                }
            }
        }
        SkillReview { visible: root.tab === 3; Layout.fillWidth: true; Layout.fillHeight: true }
        Muted {

            visible: !!SPSResearch.error
            Layout.fillWidth: true
            text: SPSResearch.error; color: Theme.err
        }

        // ---------------------------------------------------------- evolution
        ColumnLayout {
            visible: root.tab === 0
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.topMargin: 6
            spacing: 22
            Title { text: "How has Nina improved, day by day?" }
            Card {
                visible: !root.day
                Layout.fillWidth: true
                implicitHeight: empty.implicitHeight + 40
                ColumnLayout {
                    id: empty
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
                    spacing: 8
                    Body { text: "Nothing recorded yet"; font.pixelSize: 17; font.weight: Font.DemiBold }
                    Muted {
                        Layout.fillWidth: true
                        text: "Day 0 is recorded the first time you run Prioritize tasks (Nina Core → Workspace → Tasks)."
                    }
                }
            }
            RowLayout {
                visible: !!root.day
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: 16
                ListView {
                    objectName: "coreDays"
                    Layout.preferredWidth: Math.min(300, root.width * 0.3)
                    Layout.fillHeight: true
                    clip: true
                    spacing: 8
                    model: root.days
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {}
                    delegate: ItemDelegate {
                        id: dayButton
                        required property int index
                        required property var modelData
                        readonly property bool on: index === root.dayIndex
                        width: ListView.view.width
                        height: 71
                        Accessible.name: modelData.label + ", " + modelData.headline
                        onClicked: { root.dayIndex = index; root.showTests = false }
                        background: Rectangle {
                            radius: 12
                            color: dayButton.on ? Qt.rgba(0.21, 0.81, 0.93, 0.14) : dayButton.hovered ? Theme.s1 : "transparent"
                            border.color: dayButton.on || dayButton.visualFocus ? Theme.cyan : Theme.card
                        }
                        contentItem: Column {
                            leftPadding: 8
                            topPadding: 4
                            spacing: 6
                            Body { text: dayButton.modelData.label; font.weight: Font.DemiBold }
                            Muted { text: dayButton.modelData.headline; width: parent.width - 8; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                        }
                    }
                }
                ScrollView {
                    id: detail
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true
                    contentWidth: availableWidth
                    Column {
                        width: detail.availableWidth - 8
                        spacing: 12
                        Card {
                            visible: !!root.day && !root.day.changes.length
                            width: parent.width; height: 70
                            Muted { anchors { left: parent.left; leftMargin: 20; verticalCenter: parent.verticalCenter } text: "Nothing changed on this day." }
                        }
                        Repeater {
                            model: root.day ? root.day.changes : []
                            Card {
                                id: change
                                required property var modelData
                                width: parent.width
                                height: inside.implicitHeight + 40
                                ColumnLayout {
                                    id: inside
                                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
                                    spacing: 10
                                    Body { Layout.fillWidth: true; text: change.modelData.title; font.pixelSize: 18; font.weight: Font.DemiBold }
                                    Repeater {
                                        model: [["Before", change.modelData.before], ["After", change.modelData.after],
                                                ["Why", change.modelData.why], ["How", change.modelData.how],
                                                ["Kept", change.modelData.kept]].filter(function (r) { return !!r[1] })
                                        ColumnLayout {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            spacing: 13
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Body { Layout.preferredWidth: 132; Layout.alignment: Qt.AlignTop; text: modelData[0]; color: Theme.cyan; font.weight: Font.DemiBold }
                                                Body { Layout.fillWidth: true; text: modelData[1] }
                                            }
                                            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.card }
                                        }
                                    }
                                    RowLayout {
                                        spacing: 10
                                        AppButton { text: "See in Code Graph"; visible: change.modelData.eventId !== "baseline"; onClicked: root.showInGraph(change.modelData.eventId) }
                                        AppButton { text: root.showTests ? "Hide tests" : "View tests"; visible: change.modelData.tests.length > 0; onClicked: root.showTests = !root.showTests }
                                    }
                                    Repeater {
                                        model: root.showTests ? change.modelData.tests : []
                                        Muted {
                                            required property var modelData
                                            text: (modelData.passed ? "Passed   " : "Failed   ") + modelData.name
                                            color: modelData.passed ? Theme.t2 : Theme.err
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Item { visible: !root.day; Layout.fillHeight: true }
        }

        // ------------------------------------------------------- capabilities
        ColumnLayout {
            visible: root.tab === 1
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.topMargin: 6
            spacing: 22
            Title { text: "What can Nina do now?" }
            RowLayout {
                Layout.fillWidth: true
                spacing: 16
                Repeater {
                    model: [["Baseline", root.abilities.baseline + " operations"],
                            ["Generated", root.abilities.generated + (root.abilities.generated === 1 ? " capability" : " capabilities")],
                            ["Active now", root.abilities.active + " in total"]]
                    Card {
                        required property var modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 1
                        implicitHeight: 87
                        Column {
                            anchors { left: parent.left; leftMargin: 20; verticalCenter: parent.verticalCenter }
                            spacing: 5
                            Body { text: modelData[0]; font.pixelSize: 16; font.weight: Font.DemiBold }
                            Muted { text: modelData[1] }
                        }
                    }
                }
            }
            Muted { visible: !root.abilities.recorded; text: "Day 0 is not recorded yet. These are the built-in task operations." }
            ListView {
                objectName: "coreCapabilities"
                Layout.fillWidth: true; Layout.fillHeight: true
                clip: true
                spacing: 10
                model: root.abilities.rows
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                delegate: Card {
                    required property var modelData
                    width: ListView.view.width
                    height: 61
                    RowLayout {
                        anchors { fill: parent; leftMargin: 20; rightMargin: 20 }
                        Body { Layout.fillWidth: true; Layout.preferredWidth: 1; text: modelData.name; font.weight: Font.DemiBold }
                        Muted { Layout.fillWidth: true; Layout.preferredWidth: 1; text: modelData.since; horizontalAlignment: Text.AlignHCenter }
                        Muted { Layout.fillWidth: true; Layout.preferredWidth: 1; text: modelData.status; horizontalAlignment: Text.AlignRight; color: modelData.changed ? Theme.cyan : Theme.t3 }
                    }
                }
            }
        }

        // --------------------------------------------------------- code graph
        CodeGraphScreen {
            id: graph
            Layout.topMargin: 6
            visible: root.tab === 2
            Layout.fillWidth: true; Layout.fillHeight: true
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.card }
        Link {
            objectName: "coreNext"
            visible: root.tab < 3
            Layout.alignment: Qt.AlignRight
            Layout.rightMargin: -6
            font.pixelSize: 15
            text: ["Next: what can Nina do now? →", "Next: where is it in the code? →", "End of walkthrough", ""][root.tab]
            enabled: root.tab < 2
            onClicked: root.show(root.tab + 1)
        }
    }
}
