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
        nameFilters: ["Images and text (*.pdf *.jpg *.jpeg *.png *.txt *.md *.csv *.py)"]
        onAccepted: Workspace.load(selectedFile)
    }
    Dialogs.FileDialog {
        id: filePicker
        title: "Choose a file to copy or rename"
        onAccepted: { fileName.text = selectedFile.toString().split("/").pop(); Workspace.approve(false) }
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
        Connections { target: Workspace; function onChanged() { if (root.dataView.pending) Qt.callLater(function() { if (scroll && scroll.contentItem) scroll.contentItem.contentY = Math.max(0,scroll.contentHeight-scroll.availableHeight) }) } }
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
            RowLayout {
                visible: root.dataView.pages > 0
                enabled: !root.dataView.busy
                AppButton { text: "Previous"; enabled: root.dataView.page > 1; onClicked: Workspace.showPage(root.dataView.page-1) }
                Copy { text: "Page " + root.dataView.page + " of " + root.dataView.pages }
                AppButton { text: "Next"; enabled: root.dataView.page < root.dataView.pages; onClicked: Workspace.showPage(root.dataView.page+1) }
                AppButton { text: "Restore page"; onClicked: Workspace.showPage(root.dataView.page) }
            }
            Copy { visible: !!root.dataView.image; text: "Drag on the preview to keep only a region. PDF analysis uses extracted text unless cropped or scanned." }
            Image {
                id: preview
                MouseArea {
                    anchors.centerIn: parent
                    width: preview.paintedWidth
                    height: preview.paintedHeight
                    enabled: !root.dataView.busy
                    property real x0
                    property real y0
                    onPressed: function(m) { x0 = m.x; y0 = m.y }
                    Rectangle {
                        id: region
                        visible: parent.pressed
                        x: Math.min(parent.x0, Math.max(0,parent.mouseX))
                        y: Math.min(parent.y0, Math.max(0,parent.mouseY))
                        width: Math.abs(Math.min(parent.width,Math.max(0,parent.mouseX))-parent.x0)
                        height: Math.abs(Math.min(parent.height,Math.max(0,parent.mouseY))-parent.y0)
                        color: "#3323ddff"; border.color: Theme.cyan
                    }
                    onReleased: Workspace.selectRegion(region.x/width, region.y/height, region.width/width, region.height/height)
                }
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
            Heading { text: "File actions" }
            RowLayout {
                AppButton { text: "Select file"; onClicked: filePicker.open() }
                TextBox { id: fileName; Layout.fillWidth: true; placeholder: "New file name"; accessibleName: "New file name"; onTextChanged: if (root.dataView.pending) Workspace.approve(false) }
                AppButton { text: "Copy"; onClicked: Workspace.reviewFile("Copy",filePicker.selectedFile,fileName.text) }
                AppButton { text: "Rename"; onClicked: Workspace.reviewFile("Rename",filePicker.selectedFile,fileName.text) }
                AppButton { text: "Undo"; enabled: root.dataView.canUndo; onClicked: Workspace.reviewUndo() }
            }
            Heading { text: "Window controls" }
            RowLayout {
                AppButton { text: "Find windows"; onClicked: { target.current=""; Workspace.refreshWindows() } }
                Select { id: target; Layout.fillWidth: true; options: root.dataView.windows; placeholder: "Select window"; accessibleName: "Target window"; onPicked: function(v) { current=v; Workspace.approve(false) } }
            }
            RowLayout {
                Select {
                    id: inputAction
                    Layout.preferredWidth: 165
                    options: ["Move pointer","Left click","Page up","Page down","Home","End"].map(v=>({value:v,label:v}))
                    current: "Move pointer"
                    accessibleName: "Window action"
                    onPicked: function(v) { current=v; Workspace.approve(false) }
                }
                Repeater {
                    id: coords
                    model: ["X","Y"]
                    SpinBox { required property string modelData; visible: ["Move pointer","Left click"].includes(inputAction.current); editable: true; from: 0; to: 30000; Accessible.name: modelData; onValueModified: Workspace.approve(false) }
                }
                AppButton { text: "Review input"; enabled: !!target.current; onClicked: Workspace.reviewInput(target.current,inputAction.current,coords.itemAt(0).value,coords.itemAt(1).value) }
            }
            Copy { text: root.dataView.status; visible: !!text }
            Copy { text: root.dataView.pending; visible: !!text; color: Theme.cyan }
            RowLayout {
                visible: !!root.dataView.pending
                AppButton { text: "Cancel"; onClicked: Workspace.approve(false) }
                AppButton { text: "Confirm action"; primary: true; onClicked: Workspace.approve(true) }
            }
        }
    }
}
