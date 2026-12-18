import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: panel
    property var stateInfo: Studio.state
    spacing: 12
    component Note: Text {
        Layout.fillWidth:true; wrapMode:Text.Wrap; textFormat:Text.PlainText
        font.family: Theme.fontUi; color:Theme.t2
    }
    Dialogs.FileDialog {
        id: pythonPicker
        nameFilters: ["Python (*.py)"]
        onAccepted: Studio.openFile(selectedFile)
    }
    Connections {
        target: Studio
        function onLoaded(source) { editor.text=source }
    }
    function review(kind) { Studio.review(kind,editor.text,repo.text,remotePath.text) }
    RowLayout {
        AppButton { text:"Open Python file"; enabled:!panel.stateInfo.busy; onClicked:pythonPicker.open() }
        Note { text:panel.stateInfo.path || "Paste self-contained Python tests or open a file." }
    }
    ScrollView {
        Layout.fillWidth:true; Layout.preferredHeight:220
        TextArea {
            id: editor
            objectName:"patchSource"
            readOnly:panel.stateInfo.busy
            selectByMouse:true
            textFormat:TextEdit.PlainText
            color:Theme.t1; font.family:"Consolas"; font.pixelSize:14
            background:Rectangle { color:Theme.input; radius:10 }
            onTextChanged: { Studio.invalidate(); if(panel.visible) Research.clear() }
        }
    }
    RowLayout {
        enabled:!panel.stateInfo.busy
        AppButton { text:"Review edits"; enabled:!!panel.stateInfo.path; onClicked:panel.review("Apply") }
        AppButton { text:"Review undo"; enabled:panel.stateInfo.undo; onClicked:panel.review("Undo") }
        AppButton { text:"Run unittest in Docker"; onClicked:panel.review("Test") }
    }
    Note { text:"Tests use the local python:3.12-slim image without network or host folders. Reviewing GitHub reads the remote file before offering a commit." }
    RowLayout {
        enabled:!panel.stateInfo.busy
        TextBox { id:repo; Layout.fillWidth:true; placeholder:"owner/repository"; accessibleName:"Repository"; onTextChanged: { Studio.invalidate(); if(panel.visible) Research.clear() } }
        TextBox { id:remotePath; Layout.fillWidth:true; placeholder:"src/file.py"; accessibleName:"Remote path"; onTextChanged: { Studio.invalidate(); if(panel.visible) Research.clear() } }
        AppButton { text:"Review GitHub"; onClicked:panel.review("GitHub") }
    }
    ScrollView {
        visible: !!panel.stateInfo.output
        Layout.fillWidth:true; Layout.preferredHeight:180
        TextArea { readOnly:true; text:panel.stateInfo.output; textFormat:TextEdit.PlainText; wrapMode:TextEdit.Wrap; color:Theme.t1; font.family:"Consolas"; background:Rectangle{color:Theme.s1; radius:8} }
    }
    RowLayout {
        AppButton { visible:panel.stateInfo.busy || !!panel.stateInfo.action; text:"Cancel"; onClicked:Studio.cancel() }
        AppButton { visible:!!panel.stateInfo.action; text:"Confirm "+panel.stateInfo.action; primary:true; onClicked:Studio.confirm() }
    }
    Connections {
        target: Research
        function onStaged(source) { editor.text=source }
    }
    Note { text:"Propose a change with your local model. Staging replaces the editor buffer only. Review the diff and run tests before applying." }
    RowLayout {
        TextBox { id: goal; Layout.fillWidth:true; placeholder:"Describe the fix or improvement"; accessibleName:"Change goal"; onTextChanged:if(panel.visible) Research.clear() }
        AppButton {
            text:Research.state.busy ? "Cancel" : "Propose"
            enabled:!!editor.text.trim() && !!goal.text.trim() && !panel.stateInfo.busy
            onClicked: {
                Studio.invalidate()
                if(Research.state.busy) Research.clear()
                else Research.propose(editor.text,goal.text)
            }
        }
    }
    Note { visible:panel.visible && !!text; text:Research.state.output }
    AppButton { visible: Research.state.ready; text:"Stage in editor"; enabled:!panel.stateInfo.busy; onClicked:Research.stage(editor.text) }
    Component.onDestruction: Studio.closeEditor()
}
