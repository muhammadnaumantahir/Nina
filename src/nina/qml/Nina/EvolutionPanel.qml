import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: root
    spacing: 12
    readonly property var info: Evolution.state
    component Info: Text {
        Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.PlainText
        color: Theme.t2; font.family: Theme.fontUi; font.pixelSize: 14
    }
    Dialogs.FileDialog {
        id: picker
        property bool tests: false
        nameFilters: ["Python (*.py)"]
        onAccepted: Evolution.choose(selectedFile, tests)
    }
    Info { text: "Supervised self-programming"; font.pixelSize: 24; color: Theme.t1 }
    Info { text: "Choose a self-contained Python module and a separate unittest file that imports candidate. Nina runs the original and up to three revisions in Docker. Only use trusted inputs." }
    RowLayout {
        AppButton { text: "Source file"; enabled: !root.info.busy; onClicked: { picker.tests=false; picker.open() } }
        Info { text: root.info.path || "Select the file you want Nina to improve." }
    }
    RowLayout {
        AppButton { text: "Test file"; enabled: !root.info.busy; onClicked: { picker.tests=true; picker.open() } }
        Info { text: root.info.tests || "Use the same tests for every revision." }
    }
    TextBox {
        id: goal
        Layout.fillWidth: true
        accessibleName: "Change goal"
        placeholder: "What should change, and why?"
        enabled: !root.info.busy
        onTextChanged: if(root.info.action) Evolution.cancel()
    }
    Info { text: "Start sends source, tests and diagnostics to your configured local model. A confirmed edit stores the original source and report locally for rollback." }
    RowLayout {
        AppButton { text: "Start comparison"; primary:true; enabled: !root.info.busy && !!goal.text.trim() && !!root.info.path && !!root.info.tests; onClicked: Evolution.start(goal.text) }
        AppButton { text: "Review rollback"; visible: root.info.undo && !root.info.busy; onClicked: Evolution.rollback() }
        AppButton { text: "Cancel"; visible: root.info.busy || !!root.info.action; onClicked: Evolution.cancel() }
    }
    TextEdit {
        Layout.fillWidth:true; visible:!!text; text:root.info.output; textFormat:TextEdit.PlainText
        wrapMode:TextEdit.Wrap; readOnly:true; selectByMouse:true; font.family:"Consolas"; color:Theme.t1
    }
    AppButton { visible:!!root.info.action; primary:true; text:"Confirm · "+root.info.action; onClicked:Evolution.confirm() }
    Component.onDestruction: Evolution.cancel()
}
