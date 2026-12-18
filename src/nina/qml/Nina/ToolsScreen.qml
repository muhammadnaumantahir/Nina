import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

Item {
    id: root
    objectName: "toolsScreen"
    readonly property var dataView: Workspace.view
    Component.onDestruction: Workspace.clear()
    Dialogs.FileDialog {
        id: picker
        title: "Choose a file to inspect"
        nameFilters: ["Images and text (*.jpg *.jpeg *.png *.txt *.md *.csv *.py)"]
        onAccepted: Workspace.load(selectedFile)
    }
    Dialogs.FolderDialog {
        id: folder
        onAccepted: Workspace.prepare("Folder", selectedFolder.toString())
    }
    component Copy: Text {
        Layout.fillWidth: true
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: 14
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }
    component Heading: Copy {
        font.family: Theme.fontDisplay
        font.pixelSize: 25
        color: Theme.t1
    }
    ScrollView {
        id: scroll
        anchors.fill: parent
        anchors.margins: 26
        contentWidth: availableWidth
        clip: true
        ColumnLayout {
            width: scroll.availableWidth - 14
            spacing: 14
            Heading { text: "Inspect with Ollama" }
            Copy { text: "Preview a file or the primary screen before sending it to your Ollama server. Images require a vision model." }
            RowLayout {
                AppButton { text: "Choose file"; enabled: !root.dataView.busy; onClicked: picker.open() }
                AppButton { text: "Capture screen in 3s"; enabled: !root.dataView.busy; onClicked: Workspace.scheduleCapture() }
                AppButton { text: root.dataView.busy ? "Cancel" : "Clear"; onClicked: Workspace.clear() }
            }
            Image {
                visible: !!source.toString()
                source: root.dataView.image
                cache: false
                Layout.fillWidth: true
                Layout.preferredHeight: 220
                fillMode: Image.PreserveAspectFit
            }
            ScrollView {
                visible: !!root.dataView.text
                Layout.fillWidth: true
                Layout.preferredHeight: 155
                TextArea {
                    text: root.dataView.text
                    readOnly: true
                    textFormat: TextEdit.PlainText
                    wrapMode: TextEdit.Wrap
                    color: Theme.t1
                    background: Rectangle { color: Theme.input; radius: 10 }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                TextBox { id: question; Layout.fillWidth: true; placeholder: "What would you like to know?"; accessibleName: "Question" }
                AppButton {
                    primary: true
                    text: "Analyze"
                    enabled: !root.dataView.busy && !!question.text.trim() && (!!root.dataView.image || !!root.dataView.text)
                    onClicked: Workspace.analyze(question.text)
                }
            }
            Copy { visible: !!text; text: root.dataView.output; color: Theme.t1 }
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.line2; Layout.topMargin: 12 }
            Heading { text: "Desktop actions" }
            Copy { text: "Review the destination and confirm each request. Apps require Windows." }
            RowLayout {
                AppButton { text: "Calculator"; onClicked: Workspace.prepare("Calculator", "") }
                AppButton { text: "Notepad"; onClicked: Workspace.prepare("Notepad", "") }
                AppButton { text: "Choose folder"; onClicked: folder.open() }
            }
            RowLayout {
                Layout.fillWidth: true
                TextBox {
                    id: address
                    Layout.fillWidth: true
                    accessibleName: "Website URL"
                    placeholder: "https://…"
                    onTextChanged: if (root.dataView.pending) Workspace.approve(false)
                }
                AppButton { text: "Review website"; enabled: !!address.text.trim(); onClicked: Workspace.prepare("Website", address.text.trim()) }
            }
            Copy { text: root.dataView.status; visible: !!text }
            Copy { text: root.dataView.pending; visible: !!text; color: Theme.cyan }
            RowLayout {
                visible: !!root.dataView.pending
                AppButton { text: "Cancel"; onClicked: Workspace.approve(false) }
                AppButton { text: "Confirm open"; primary: true; onClicked: Workspace.approve(true) }
            }
        }
    }
}
