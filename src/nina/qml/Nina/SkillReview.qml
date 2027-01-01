import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls

ColumnLayout {
    id: lab
    objectName: "skillReview"
    spacing: 18
    property int selectedId: -1
    readonly property var jobs: visible ? DesktopTools.jobs : []
    readonly property var job: jobs.find(j=>j.id===selectedId) || jobs[0] || null
    readonly property bool ready: !DesktopTools.view.busy && !DesktopTools.view.pending
    function request(command) {
        if (ready) DesktopTools.route(command)
        else DesktopTools.showPanel()
    }
    component Copy: Text {
        Layout.fillWidth: true
        font.family: Theme.fontUi; font.pixelSize: 15
        color: Theme.t2; wrapMode: Text.Wrap; textFormat: Text.PlainText
    }
    RowLayout {
        Copy { text: "Skills"; font.pixelSize: 30; font.bold: true; color: Theme.t1 }
        AppButton { text: form.visible ? "Back to skills" : "New skill"; icon: "graph"; onClicked: form.visible=!form.visible }
        AppButton { visible: lab.jobs.some(j=>j.stage==="queued"); text: "Build next"; enabled: lab.ready; onClicked: lab.request("build next") }
        AppButton { visible: !lab.ready; primary: true; text: "Open review"; onClicked: DesktopTools.showPanel() }
    }
    GridLayout {
        id: form
        visible: false; columns: 2; columnSpacing: 12; rowSpacing: 10
        component Field: Controls.TextField {
            Layout.fillWidth: true; implicitHeight: 44
            color: Theme.t1; placeholderTextColor: Theme.t3; leftPadding: 14
            Accessible.name: placeholderText
            validator: RegularExpressionValidator { regularExpression: /[^|]{1,140}/ }
            background: Rectangle { radius: 10; color: Theme.input; border.color: parent.activeFocus ? Theme.cyan : Theme.card }
        }
        Field { id: nameField; placeholderText: "Name, e.g. slugger"; validator: RegularExpressionValidator { regularExpression: /[a-z][a-z0-9-]{1,31}/ } }
        Field { id: goal; placeholderText: "Goal, e.g. slug" }
        Field { id: sample; placeholderText: "Example input, e.g. Hello World" }
        Field { id: result; placeholderText: "Expected output, e.g. hello-world" }
        Copy { text: "Text skills only. Examples are saved locally."; font.pixelSize: 13 }
        AppButton {
            text: "Review request"; primary: true
            enabled: lab.ready && [nameField,goal,sample,result].every(f=>f.acceptableInput && f.text.trim())
            onClicked: { lab.request("build skill "+[nameField,goal,sample,result].map(f=>f.text.trim()).join(" | ")); form.visible=false }
        }
    }
    Copy { visible: !lab.job && !form.visible; text: "No skills yet. Choose New skill to teach Nina a text transformation." }
    RowLayout {
        Layout.fillWidth: true; Layout.fillHeight: true; spacing: 18
        visible: !!lab.job && !form.visible
        ListView {
            Layout.preferredWidth: Math.min(280,lab.width*.31); Layout.fillHeight: true
            model: lab.jobs; spacing: 8; clip: true
            Controls.ScrollBar.vertical: Controls.ScrollBar {}
            delegate: Controls.ItemDelegate {
                required property var modelData
                width: ListView.view.width; height: 72
                onClicked: lab.selectedId=modelData.id
                Accessible.name: modelData.name+", "+modelData.stage
                background: Rectangle {
                    color: parent.hovered ? Theme.s2 : Theme.s1; radius: 12
                    border.color: parent.visualFocus || lab.job?.id===modelData.id ? Theme.cyan : Theme.card
                }
                contentItem: Column {
                    spacing: 5
                    Text { width: parent.width; text: modelData.name; font.pixelSize: 16; color: Theme.t1; elide: Text.ElideRight }
                    Text { text: "#"+modelData.id+"   ·   "+modelData.stage; color: modelData.stage==="review" ? Theme.warn : Theme.t2 }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true
            color: Theme.s1; radius: 18; border.color: Theme.card
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 22; spacing: 14
                Copy { text: lab.job?.name || ""; color: Theme.t1; font.pixelSize: 23; elide: Text.ElideRight; maximumLineCount: 1 }
                Copy { text: lab.job?.goal || ""; maximumLineCount: 2; elide: Text.ElideRight }
                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.card }
                Copy {
                    text: ({review:"Checks passed. Review the example and steps before activation.",active:"In use. Roll back to restore the previous version.",queued:"Waiting to build. Jobs run in queue order.",rejected:"Checks failed. Review the job before trying again."})[lab.job?.stage] || lab.job?.stage || ""
                    color: Theme.cyan
                }
                ColumnLayout {
                    visible: !!lab.job?.operations?.length && !form.visible
                    spacing: 12
                    Copy { text: "Verified steps"; font.pixelSize: 13 }
                    Flow {
                        Layout.fillWidth: true; Layout.preferredHeight: childrenRect.height; spacing: 8
                        Repeater {
                            model: lab.job?.operations || []
                            Rectangle {
                                width: step.implicitWidth+28; height: 42
                                radius: 12; color: "#103449"; border.color: "#20627C"
                                Text {
                                    id: step; anchors.centerIn: parent
                                    text: (index+1)+"   "+modelData; textFormat: Text.PlainText
                                    color: Theme.cyan; font.pixelSize: 15
                                }
                            }
                        }
                    }
                    Copy { text: "Built-in operations only"; font.pixelSize: 13 }
                }
                Item { Layout.fillHeight: true }
                Flow {
                    Layout.fillWidth: true; Layout.preferredHeight: childrenRect.height; spacing: 8
                    enabled: lab.ready
                    AppButton { text: "View details"; onClicked: lab.request("review job "+lab.job.id) }
                    AppButton { visible: lab.job?.stage==="review"; primary: true; text: "Activate"; onClicked: lab.request("activate skill "+lab.job.id) }
                    AppButton { visible: lab.job?.stage==="active"; text: "Roll back"; onClicked: lab.request("rollback skill "+lab.job.name) }
                    AppButton { visible: ["review","queued"].includes(lab.job?.stage); danger: true; text: "Cancel job"; onClicked: lab.request("cancel job "+lab.job.id) }
                }
            }
        }
    }
    Item { visible: !lab.job || form.visible; Layout.fillHeight: true }
}
