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
        onAccepted: { scopeField.clear(); ProjectEvolution.choose_project(selectedFolder) }
    }
    Dialogs.FileDialog {
        id: reportPicker
        fileMode: Dialogs.FileDialog.SaveFile
        defaultSuffix: "txt"
        nameFilters: ["Evidence report (*.txt)"]
        onAccepted: ProjectEvolution.save_report(selectedFile)
    }
    Info { text: "Project evolution"; font.pixelSize: 24; color: Theme.t1 }
    Info { text: "Choose a trusted Python project with packages and unittest tests (up to 96 files and 256 KiB). Docker compares the entire Python snapshot. Nina edits a bounded selection of source modules." }
    RowLayout {
        AppButton { text: "Choose project"; enabled: !root.info.busy; onClicked: picker.open() }
        Info { text: root.info.path || "Select a disposable project folder." }
    }
    Info { text: root.info.files.length + " Python files · " + root.info.editable.length + " editable modules" }
    Info { text: root.info.files.join(", ") }
    TextBox {
        id: scopeField
        Layout.fillWidth: true
        accessibleName: "Editable source paths"
        placeholder: "Optional: comma-separated module paths (blank = automatic)"
        enabled: !root.info.busy
        onTextChanged: if(root.info.action) ProjectEvolution.cancel()
    }
    Info { text: root.info.scope.length ? "Selected scope · " + root.info.scope.join(", ") : "Up to eight modules and 8 KB per revision. Test and support files remain unchanged." }
    TextBox {
        id: goal
        Layout.fillWidth: true
        accessibleName: "Project change goal"
        placeholder: "What needs to improve?"
        enabled: !root.info.busy
        onTextChanged: if(root.info.action) ProjectEvolution.cancel()
    }
    Info { text: "Only bounded source, test excerpts, project paths and the goal are sent to the configured local model. Confirmed changes write to the selected folder. A durable recovery journal retains originals, candidates and test evidence." }
    RowLayout {
        AppButton { text: "Start comparison"; primary: true; enabled: !root.info.busy && !!goal.text.trim() && !!root.info.path; onClicked: ProjectEvolution.start(goal.text,scopeField.text) }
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
    Info { text: "Evolution history"; font.pixelSize: 20; color: Theme.t1; visible: root.info.revisions.length > 0 }
    Repeater {
        model: root.info.revisions
        RowLayout {
            required property var modelData
            Layout.fillWidth: true
            Info { text: "Revision " + modelData.id + " · " + modelData.status + " · " + modelData.created + " UTC\n" +
                         modelData.beforeFiles + " → " + modelData.afterFiles + " files · " +
                         modelData.beforeBytes + " → " + modelData.afterBytes + " bytes\n" +
                         modelData.paths.join(", ") }
            AppButton { text: "Evidence"; enabled: !root.info.busy && !root.info.action; onClicked: ProjectEvolution.show_revision(modelData.id) }
        }
    }
    AppButton { text: "Export selected evidence"; visible: root.info.selectedRevision > 0; enabled: !root.info.busy && !root.info.action; onClicked: reportPicker.open() }
    Component.onDestruction: ProjectEvolution.cancel()
}
