import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: root
    spacing: 12
    readonly property var info: ProjectEvolution.state
    component Info: Text {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: 14
    }
    Dialogs.FolderDialog {
        id: picker
        onAccepted: ProjectEvolution.choose_project(selectedFolder)
    }
    Info { text: "Project evolution"; font.pixelSize: 24; color: Theme.t1 }
    Info { text: "Choose a small trusted folder of Python modules and test_*.py files (up to 12 files and 16 KB). Docker tests all selected modules together. Nina can add modules and change existing implementations while preserving test files and interfaces." }
    RowLayout {
        AppButton { text: "Choose project"; enabled: !root.info.busy; onClicked: picker.open() }
        Info { text: root.info.path || "Select a disposable project folder." }
    }
    Info { text: root.info.files.join(", ") }
    TextBox {
        id: goal
        Layout.fillWidth: true
        accessibleName: "Project change goal"
        placeholder: "What needs to improve?"
        enabled: !root.info.busy
        onTextChanged: if(root.info.action) ProjectEvolution.cancel()
    }
    Info { text: "Only the listed Python files and goal are sent to the configured local model. Confirmed changes write to the selected folder. A durable recovery journal retains originals, candidates and test evidence." }
    RowLayout {
        AppButton { text: "Start comparison"; primary: true; enabled: !root.info.busy && !!goal.text.trim() && !!root.info.path; onClicked: ProjectEvolution.start(goal.text) }
        AppButton { text: "Review recovery"; visible: root.info.undo && !root.info.busy; onClicked: ProjectEvolution.rollback() }
        AppButton { text: "Cancel"; visible: root.info.busy || !!root.info.action; onClicked: ProjectEvolution.cancel() }
    }
    TextEdit {
        Layout.fillWidth: true
        visible: !!text
        text: root.info.output
        textFormat: TextEdit.PlainText
        wrapMode: TextEdit.Wrap
        readOnly: true
        selectByMouse: true
        font.family: "Consolas"
        color: Theme.t1
    }
    AppButton { visible: !!root.info.action; primary: true; text: "Confirm · " + root.info.action; onClicked: ProjectEvolution.confirm() }
    Component.onDestruction: ProjectEvolution.cancel()
}
