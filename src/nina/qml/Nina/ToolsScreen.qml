import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

Item {
    id: root
    objectName: "toolsScreen"
    property string initialTab: "inspect"
    readonly property var dataView: Workspace.view
    Component.onDestruction: { Workspace.clear(); Research.clear(); if (Planner.priorityResearch.busy || Planner.priorityResearch.review) Planner.cancelPriority() }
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
    Segmented {
        id: tabs
        objectName: "toolsTabs"
        anchors { top: parent.top; left: parent.left; margins: 24 }
        current: root.initialTab
        options: [{label:"Inspect", value:"inspect"}, {label:"Desktop",value:"desktop"},
                  {label:"Tasks",value:"tasks"}, {label:"Developer",value:"developer"},{label:"Patch",value:"patch"},{label:"Knowledge",value:"knowledge"},{label:"Evolution",value:"evolution"},{label:"Project",value:"project"}]
        onPicked: function(v) {
            if (current === v) return
            Workspace.clear()
            Research.clear()
            if(current==="evolution") Evolution.cancel()
            if(current==="project") ProjectEvolution.cancel()
            if(current==="tasks" && (Planner.priorityResearch.busy || Planner.priorityResearch.review)) Planner.cancelPriority()
            Studio.invalidate()
            current = v
            scroll.contentItem.contentY = 0
        }
    }
    ScrollView {
        id: scroll
        Connections { target: Workspace; function onChanged() { if (root.dataView.pending) Qt.callLater(function() { if (scroll && scroll.contentItem) scroll.contentItem.contentY = Math.max(0,scroll.contentHeight-scroll.availableHeight) }) } }
        anchors.fill: parent
        anchors.margins: 26
        anchors.topMargin: 82
        contentWidth: availableWidth
        clip: true
        ColumnLayout {
            width: scroll.availableWidth - 14
            spacing: 14
            PatchPanel { Layout.fillWidth: true; visible: tabs.current === "patch" }
            KnowledgePanel { Layout.fillWidth:true; visible:tabs.current === "knowledge" }
            EvolutionPanel { Layout.fillWidth:true; visible:tabs.current === "evolution" }
            ProjectEvolutionPanel { Layout.fillWidth:true; visible:tabs.current === "project" }
            ColumnLayout {
            Layout.fillWidth: true
            spacing: 12
            visible: tabs.current === "inspect" || tabs.current === "developer"
            Heading { text: tabs.current === "developer" ? "Python review" : "Inspect with Ollama" }
            Copy { visible: tabs.current === "developer"; text: "Check Python syntax and common mistakes without executing the file. Use Analyze to ask Ollama about a fix." }
            Copy { visible: tabs.current === "inspect"; text: "Preview a file or the primary screen before sending it to your Ollama server. Images require a vision model." }
            RowLayout {
                AppButton { text: "Choose file"; enabled: !root.dataView.busy; onClicked: picker.open() }
                AppButton { visible: tabs.current === "inspect"; text: "Capture screen in 3s"; enabled: !root.dataView.busy; onClicked: Workspace.scheduleCapture() }
                AppButton { visible: tabs.current === "developer"; enabled: !!root.dataView.text && !root.dataView.busy; text: "Check Python"; onClicked: Workspace.checkPython() }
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
            }
            ColumnLayout {
                Layout.fillWidth: true
                visible: tabs.current === "developer"
                spacing: 12
                Heading { text: "GitHub" }
                RowLayout {
                    TextBox { id: repository; Layout.fillWidth: true; placeholder: "owner/repository"; accessibleName: "GitHub repository"; onTextChanged: if(root.dataView.pending) Workspace.approve(false) }
                    Select {
                        id: gitView; Layout.preferredWidth: 170
                        current: "Code"
                        options: ["Code","Issues","Pull requests","Actions"].map(v=>({value:v,label:v}))
                        accessibleName: "GitHub view"
                        onPicked: function(v) { current=v; Workspace.approve(false) }
                    }
                    AppButton { text: "Review link"; onClicked: Workspace.github(repository.text,gitView.current) }
                }
            }
            ColumnLayout {
                visible: tabs.current === "tasks"
                Layout.fillWidth: true
                spacing: 12
                id: taskPanel
                property string editing: ""
                Heading { text: "Tasks and reminders" }
                Copy { text: "Use local time or leave the reminder blank. Nina shows overdue reminders when you reopen the app." }
                RowLayout {
                    TextBox { id: task; Layout.fillWidth: true; placeholder: "Task title"; accessibleName: "Task title" }
                    TextBox { id: due; Layout.preferredWidth: 198; placeholder: "YYYY-MM-DD HH:MM"; accessibleName: "Remind at" }
                    AppButton {
                        primary: true; text: taskPanel.editing ? "Save task" : "Add task"; enabled: !!task.text.trim()
                        onClicked: {
                            const ok = taskPanel.editing ? Planner.edit(taskPanel.editing,task.text,due.text) : Planner.add(task.text,due.text)
                            if(ok) { taskPanel.editing=""; task.clear(); due.clear() }
                        }
                    }
                }
                AppButton { visible:!!taskPanel.editing; text:"Cancel edit"; onClicked:{ taskPanel.editing=""; task.clear(); due.clear() } }
                Copy { text: Planner.error; visible: !!text; color: Theme.err }
                RowLayout {
                    Layout.fillWidth: true
                    AppButton { text: "Prioritize tasks"; enabled: !Planner.priorityResearch.busy && !Planner.priorityResearch.review; onClicked: Planner.prioritize() }
                    AppButton { text: "Generate candidate"; visible: Planner.priorityResearch.canGenerate; onClicked: Planner.generatePriority() }
                    AppButton { text: "Cancel"; visible: Planner.priorityResearch.busy || Planner.priorityResearch.review || Planner.priorityResearch.canGenerate; onClicked: Planner.cancelPriority() }
                    AppButton { text: "Revert priority"; enabled: !Planner.priorityResearch.busy && !Planner.priorityResearch.review; visible: Planner.priorityResearch.active; onClicked: Planner.reviewRevert() }
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: Planner.priorityResearch.active
                    enabled: !Planner.priorityResearch.busy && !Planner.priorityResearch.review
                    AppButton { text: "Evaluate feedback"; onClicked: Planner.evaluatePriority(false) }
                    AppButton { text: "Test isolated repair"; onClicked: Planner.evaluatePriority(true) }
                }
                Copy { text: Planner.researchStatus; visible: !!text }
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: Planner.priorityResearch.candidateReview
                    Copy { text: "Verified candidate source"; color: Theme.t1 }
                    ScrollView {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 140
                        TextArea {
                            readOnly: true
                            text: Planner.priorityResearch.source
                            textFormat: TextEdit.PlainText
                            wrapMode: TextEdit.Wrap
                            color: Theme.t1
                            background: Rectangle { color: Theme.input; radius: 10 }
                        }
                    }
                    Copy { text: "Independent checks: " + Object.keys(Planner.priorityResearch.checks).map(k => k + ": " + (Planner.priorityResearch.checks[k] ? "pass" : "fail")).join(", ") }
                    Copy { text: "Local STATUS delta (repository not published): " + Planner.priorityResearch.statusDelta }
                    AppButton { primary: true; text: "Approve tested priority module"; onClicked: Planner.approvePriority() }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: Planner.priorityResearch.revertReview
                    Copy { text: "Rollback review"; color: Theme.t1 }
                    Copy { text: Planner.priorityResearch.statusDelta; wrapMode: Text.WrapAnywhere }
                    AppButton { primary: true; text: "Confirm previous checkpoint"; onClicked: Planner.revertPriority() }
                }
                Exchange { Layout.fillWidth: true }
                Copy { text: "No saved tasks."; visible: !Planner.tasks.length }
                Repeater {
                    model: Planner.tasks
                    Rectangle {
                        id: card
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: Math.max(70, taskTitle.implicitHeight+30)
                        radius: 12; color: Theme.s1; border.color: Theme.line1
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 10
                            Copy { id: taskTitle; text: card.modelData.title + (card.modelData.priority ? " · " + card.modelData.priority : "") + (card.modelData.importance === "high" ? " · High importance" : "") + (card.modelData.due ? "\n" + card.modelData.due : ""); font.strikeout: !!card.modelData.done }
                            AppButton {
                                text: card.modelData.markedImportant ? "Unmark" : "Important"
                                visible: Planner.priorityResearch.active && !card.modelData.done
                                enabled: !Planner.priorityResearch.busy && !Planner.priorityResearch.review
                                onClicked: Planner.feedbackImportance(card.modelData.id, !card.modelData.markedImportant)
                            }
                            AppButton { text:"Edit"; onClicked:{ taskPanel.editing=card.modelData.id; task.text=card.modelData.title; due.text=card.modelData.due; task.forceActiveFocus() } }
                            AppButton { text: card.modelData.done ? "Reopen" : "Done"; onClicked: Planner.change(card.modelData.id,card.modelData.done ? "reopen" : "complete") }
                            AppButton {
                                property bool confirming: false
                                text: confirming ? "Confirm removal" : "Remove"; danger: confirming
                                onClicked: if(confirming) Planner.change(card.modelData.id,"remove"); else confirming=true
                            }
                        }
                    }
                }
            }
            ColumnLayout {
            visible: tabs.current === "desktop"
            Layout.fillWidth: true
            spacing: 12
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
                    options: ["Move pointer","Left click","Page up","Page down","Home","End","Type text"].map(v=>({value:v,label:v}))
                    current: "Move pointer"
                    accessibleName: "Window action"
                    onPicked: function(v) { current=v; Workspace.approve(false) }
                }
                Repeater {
                    id: coords
                    model: ["X","Y"]
                    RowLayout {
                        required property string modelData
                        visible: ["Move pointer","Left click"].includes(inputAction.current)
                        property alias value: number.value
                        Text { text: parent.modelData; color: Theme.t2 }
                        SpinBox {
                            id: number
                            Layout.preferredWidth: 124
                            editable: true; from: 0; to: 30000
                            palette.base: Theme.input; palette.button: Theme.s2
                            palette.text: Theme.t1; palette.buttonText: Theme.t1
                            Accessible.name: parent.modelData
                            onValueModified: Workspace.approve(false)
                        }
                    }
                }
                TextBox { id: typed; Layout.fillWidth: true; visible:inputAction.current==="Type text"; placeholder:"Text to insert"; accessibleName:"Text to type"; onTextChanged:Workspace.approve(false) }
                AppButton { text: "Review input"; enabled: !!target.current; onClicked: {
                    if(inputAction.current==="Type text") Workspace.reviewText(target.current,typed.text)
                    else Workspace.reviewInput(target.current,inputAction.current,coords.itemAt(0).value,coords.itemAt(1).value)
                } }
            }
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
