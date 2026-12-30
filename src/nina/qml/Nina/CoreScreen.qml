import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    signal openTools(string tab)
    signal openResearch()
    signal openModels()
    property string tab: "Memory"
    property string kind: "personal"
    property int editing: 0
    property int previousDays: 0
    property string selectedStyle: NinaCore.style
    property string filterKind: ""
    property string focusNode: ""
    property var recalled: []
    property string notice: ""
    property string pendingDelete: ""
    readonly property var matches: NinaCore.facts.filter(function(f) {
        if (root.tab === "Graph")
            return !focusNode || [f.subject, f.value].some(function(v) { return v.toLowerCase() === focusNode.toLowerCase() })
        return (!filterKind || filterKind === f.kind || (filterKind === "review" && !!f.review)) &&
            [f.subject, f.relation, f.value].join(" ").toLowerCase().includes(search.text.trim().toLowerCase())
    })
    function stamp(seconds) {
        return seconds ? Qt.formatDateTime(new Date(seconds * 1000), "dd MMM yyyy hh:mm") : "Never"
    }
    function edit(f) {
        editing = f ? f.id : 0
        draftText.clear()
        subject.text = f ? f.subject : ""
        relation.text = f ? f.relation : ""
        value.text = f ? f.value : ""
        if (f) kind = f.kind
        importance.value = f ? f.importance : 3
        confidence.value = f ? f.confidence : 100
        expiry.value = f && f.expires ? Math.max(1,Math.ceil((f.expires * 1000 - Date.now()) / 86400000)) : 0
        previousDays = expiry.value
        notice = ""
        scroll.contentItem.contentY = 0
    }
    component Copy: Text {
        Layout.fillWidth: true
        font.family: Theme.fontUi
        font.pixelSize: 14
        textFormat: Text.PlainText
        color: Theme.t2
        wrapMode: Text.Wrap
    }
    component Header: Copy {
        font.family: Theme.fontDisplay
        font.pixelSize: 21
        font.weight: Font.DemiBold
        color: Theme.t1
    }
    component NumberField: SpinBox {
        id: field
        implicitWidth: 132
        implicitHeight: 38
        editable: true
        background: Rectangle { color: Theme.input; border.color: Theme.line2; radius: 9 }
        contentItem: TextInput {
            text: field.displayText
            color: Theme.t1
            font.family: Theme.fontUi
            font.pixelSize: 14
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            validator: field.validator
            selectByMouse: true
        }
        up.indicator: Text {
            text: "+"
            color: field.up.pressed ? Theme.t1 : Theme.cyan
            font.pixelSize: 20
            width: 32
            height: parent.height
            x: parent.width - width
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        down.indicator: Text {
            text: "−"
            color: field.down.pressed ? Theme.t1 : Theme.cyan
            font.pixelSize: 20
            width: 32
            height: parent.height
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }
    component Card: Rectangle {
        default property alias contents: inside.data
        Layout.fillWidth: true
        implicitHeight: inside.implicitHeight + 32
        color: Theme.s1
        border.color: Theme.line2
        radius: 14
        ColumnLayout {
            id: inside
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 16 }
            spacing: 10
        }
    }
    Connections {
        target: NinaCore
        function onChanged() { root.recalled = [] }
    }
    Component.onCompleted: { NinaCore.refresh(); SPSResearch.refresh() }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            Header { text: "Memory and brain"; font.pixelSize: 28 }
            Copy { horizontalAlignment: Text.AlignRight; text: NinaCore.facts.length + (NinaCore.facts.length === 1 ? " memory" : " memories") + "   ·   " + (Settings.currentProvider.display_name || "Preview") }
        }
        Segmented {
            current: root.tab
            options: ["Memory","Graph","DNA","Brain","Skills","Evolution"].map(function(t) { return {value:t,label:t} })
            onPicked: function(t) { root.tab = t; scroll.contentItem.contentY = 0 }
        }
        ScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                width: scroll.availableWidth - 15
                spacing: 14
                Card {
                    visible: root.tab === "Memory"
                    RowLayout {
                        Header { text: root.editing ? "Edit memory" : "Remember a fact" }
                        Select {
                            Layout.preferredWidth: 200
                            options: NinaCore.kinds
                            current: root.kind
                            enabled: !root.editing
                            accessibleName: "Memory type"
                            onPicked: function(v) { root.kind = v }
                        }
                    }
                    RowLayout {
                        visible: !root.editing
                        TextBox {
                            id: draftText
                            Layout.fillWidth: true
                            placeholder: "Optional sentence, e.g. Atlas uses Python"
                            accessibleName: "Draft a relationship from a sentence"
                        }
                        AppButton {
                            text: "Extract fact"
                            enabled: !!draftText.text.trim()
                            onClicked: {
                                const draft = NinaCore.draft(draftText.text)
                                if (!draft.subject) {
                                    root.notice = "Enter the relationship in the three fields."
                                    return
                                }
                                subject.text = draft.subject
                                relation.text = draft.relation
                                value.text = draft.value
                                root.notice = "Review the fields before saving."
                            }
                        }
                    }
                    RowLayout {
                        TextBox { id: subject; Layout.fillWidth: true; placeholder: "Subject"; accessibleName: placeholder }
                        TextBox { id: relation; Layout.fillWidth: true; placeholder: "Relationship"; accessibleName: placeholder }
                        TextBox { id: value; Layout.fillWidth: true; placeholder: "Value"; accessibleName: placeholder }
                    }
                    RowLayout {
                        Copy { text: "Importance" }
                        NumberField { id: importance; from: 1; to: 5; value: 3; editable: true }
                        Copy { text: "Confidence %" }
                        NumberField { id: confidence; from: 0; to: 100; value: 100; editable: true }
                        Copy { text: "Expiry (days)" }
                        NumberField { id: expiry; from: 0; to: 3650; editable: true }
                    }
                    Copy {
                        text: root.kind === "working" ? "Cleared when Nina closes." :
                              root.kind === "short" ? "Defaults to one day." :
                              "Saved on this PC. Set expiry to 0 to keep indefinitely. Matching facts can be recalled in local chats."
                    }
                    RowLayout {
                        AppButton {
                            primary: true
                            text: root.editing ? "Save changes" : "Save memory"
                            onClicked: {
                                const error = NinaCore.save({id: root.editing, kind: root.kind,
                                    subject: subject.text, relation: relation.text, value: value.text,
                                    importance: importance.value, confidence: confidence.value, days: expiry.value, previousDays: root.previousDays})
                                if (!error) root.edit(null)
                                root.notice = error || "Saved"
                            }
                        }
                        AppButton { visible: !!root.editing; text: "Cancel"; onClicked: root.edit(null) }
                        Copy { text: root.notice }
                    }
                }
                RowLayout {
                    visible: root.tab === "Memory"
                    TextBox { id: search; Layout.fillWidth: true; placeholder: "Search memories"; accessibleName: placeholder }
                    Select {
                        Layout.preferredWidth: 190
                        accessibleName: "Filter by type"
                        current: root.filterKind
                        options: [{label:"All types",value:""},{label:"Needs review",value:"review"}].concat(NinaCore.kinds)
                        onPicked: function(v) { root.filterKind = v }
                    }
                    AppButton {
                        text: "Recall"
                        enabled: !!search.text.trim() && Settings.values["memory.enabled"]
                        onClicked: {
                            root.recalled = NinaCore.find(search.text)
                            root.notice = root.recalled.length ? "" : "No matching facts to recall."
                        }
                    }
                    AppButton { text: "Reminders"; onClicked: root.openTools("tasks") }
                }
                Card {
                    visible: root.tab === "Memory" && root.recalled.length > 0
                    Header { text: "Local recall" }
                    Copy { text: root.recalled.join("\n") }
                    AppButton { text: "Close"; onClicked: root.recalled = [] }
                }
                Card {
                    visible: root.tab === "Memory" && root.kind === "prospective"
                    Header { text: "Schedule a reminder" }
                    Copy { text: "Create a separate task from the current subject and value. Reminders stay in Tasks until you remove them." }
                    RowLayout {
                        TextBox { id: due; Layout.fillWidth: true; placeholder: "YYYY-MM-DD HH:MM"; accessibleName: "Reminder time" }
                        AppButton {
                            text: "Add reminder"
                            enabled: !!due.text.trim() && !!subject.text.trim() && !!value.text.trim()
                            onClicked: {
                                if (Planner.add(subject.text + " " + relation.text + " " + value.text,due.text)) {
                                    root.notice = "Reminder scheduled"
                                    due.clear()
                                } else root.notice = Planner.error
                            }
                        }
                    }
                }
                RowLayout {
                    visible: root.tab === "Graph"
                    Header { text: root.focusNode || "Knowledge graph" }
                    AppButton { text: "All relationships"; enabled: !!root.focusNode; onClicked: root.focusNode = "" }
                }
                Copy {
                    visible: ["Memory","Graph"].includes(root.tab) && !root.matches.length
                    text: NinaCore.facts.length ? "No matching memories." : "Save your first memory to see its connections."
                }
                Repeater {
                    model: ["Memory","Graph"].includes(root.tab) ? root.matches : []
                    delegate: Card {
                        required property var modelData
                        readonly property string key: modelData.kind + modelData.id
                        RowLayout {
                            visible: root.tab === "Graph"
                            AppButton { Layout.maximumWidth: 230; text: modelData.subject; onClicked: root.focusNode = modelData.subject }
                            Copy { text: "──  " + modelData.relation + "  →"; horizontalAlignment: Text.AlignHCenter }
                            AppButton { Layout.maximumWidth: 230; text: modelData.value.slice(0,30); onClicked: root.focusNode = modelData.value }
                        }
                        Copy { color: Theme.t1; font.pixelSize: 16; text: modelData.subject + "  ·  " + modelData.relation + "  ·  " + modelData.value }
                        Copy { visible: !!modelData.review; text: modelData.review; color: Theme.warn }
                        Copy { text: modelData.kind + "   /   " + modelData.source + "   /   Importance " + modelData.importance + " of 5   /   Confidence " + modelData.confidence + "%" }
                        Copy { text: "Created " + root.stamp(modelData.created) + "    Updated " + root.stamp(modelData.updated) + "\nLast recalled " + root.stamp(modelData.last_used) + "    Expires " + root.stamp(modelData.expires) }
                        RowLayout {
                            visible: root.tab === "Memory"
                            AppButton { text: "Edit"; onClicked: root.edit(modelData) }
                            AppButton {
                                text: root.pendingDelete === key ? "Confirm forget" : "Forget"
                                danger: true
                                onClicked: {
                                    if (root.pendingDelete !== key) { root.pendingDelete = key; return }
                                    if (root.editing === modelData.id && root.kind === modelData.kind) root.edit(null)
                                    root.pendingDelete = ""
                                    NinaCore.forget(modelData.kind,modelData.id)
                                }
                            }
                        }
                    }
                }
                Card {
                    visible: root.tab === "DNA"
                    Header { text: "Response style  ·  " + NinaCore.style }
                    RowLayout {
                        Select { current: root.selectedStyle; options: NinaCore.styles; accessibleName: "Style"; onPicked: function(v) { root.selectedStyle = v } }
                        AppButton { text: "Approve change"; enabled: root.selectedStyle !== NinaCore.style; onClicked: NinaCore.approveStyle(root.selectedStyle) }
                    }
                    Repeater {
                        model: NinaCore.revisions
                        delegate: RowLayout {
                            required property var modelData
                            Copy { text: "v" + modelData.version + "   " + modelData.style + "   ·   " + root.stamp(modelData.updated) }
                            AppButton { text: "Restore"; enabled: modelData.style !== NinaCore.style; onClicked: { root.selectedStyle = modelData.style; NinaCore.approveStyle(modelData.style) } }
                        }
                    }
                }
                Repeater {
                    model: root.tab === "DNA" ? Settings.dnaComponents : []
                    delegate: Card {
                        required property var modelData
                        Header { text: modelData.title }
                        Copy { text: modelData.description }
                    }
                }
                RowLayout {
                    visible: root.tab === "Brain"
                    Header { text: "Nina Auto  ·  Recent attempts" }
                    AppButton { text: "Manage providers"; onClicked: root.openModels() }
                }
                Copy { visible: root.tab === "Brain"; text: "Balanced routing learns from response times, failures and your ratings. Results cover the last 100 Nina Auto attempts." }
                Repeater {
                    model: root.tab === "Brain" ? NinaCore.performance : []
                    delegate: Card {
                        required property var modelData
                        Copy { color: Theme.t1; text: modelData.provider + " / " + modelData.model + "  ·  " + modelData.task }
                        Copy { visible: !!modelData.advice; text: modelData.advice; color: Theme.warn }
                        Copy { text: modelData.replies + " replies in " + modelData.count + " attempts   ·   " +
                            (modelData.replies ? modelData.latency + " ms average" : "No successful reply") + "   ·   Feedback " + modelData.feedback }
                    }
                }
                Copy { visible: root.tab === "Brain" && !NinaCore.events.length; text: "No Nina Auto attempts recorded yet." }
                Repeater {
                    model: root.tab === "Brain" ? NinaCore.events : []
                    delegate: Card {
                        required property var modelData
                        Copy { color: Theme.t1; text: modelData.provider + "  /  " + modelData.model }
                        RowLayout {
                            Copy { text: root.stamp(modelData.created) + "  ·  " + modelData.task + "  ·  " + modelData.elapsed + " ms  ·  " + modelData.outcome }
                            Segmented {
                                visible: modelData.outcome === "reply"
                                options: [{label:"Helpful",value:1},{label:"Unrated",value:0},{label:"Poor",value:-1}]
                                current: modelData.rating
                                onPicked: function(v) { NinaCore.rate(modelData.id,v) }
                            }
                        }
                    }
                }
                Header { visible: root.tab === "Skills"; text: "Registered task skills" }
                Repeater {
                    model: root.tab === "Skills" ? NinaCore.skills : []
                    delegate: Card {
                        required property var modelData
                        Header { text: modelData.intent }
                        Copy { text: modelData.capability_id + "  ·  v" + modelData.version + "  ·  " + modelData.lifecycle + "  ·  " + modelData.owner }
                        Copy {
                            visible: modelData.successes + modelData.failures > 0
                            text: modelData.successes + " successful   ·   " + modelData.failures + " failed   ·   Last used " + root.stamp(modelData.updated)
                        }
                        Copy { text: modelData.verification_contract + "  /  " + modelData.source_path }
                    }
                }
                Card {
                    visible: root.tab === "Evolution" || root.tab === "Skills"
                    Header { text: "Task prioritization" }
                    Copy { text: Planner.priorityResearch.active ? "Active revision " + Planner.priorityResearch.revision : "No generated priority revision active." }
                    RowLayout {
                        AppButton { primary: true; text: "Review task skills"; onClicked: root.openTools("tasks") }
                        AppButton { text: "Research evidence"; onClicked: root.openResearch() }
                    }
                }
                Card {
                    visible: root.tab === "Evolution"
                    Header { text: "Supervised changes" }
                    Copy { text: "Choose a target, run its checks and review the proposed change before approval." }
                    RowLayout {
                        AppButton { text: "Module evolution"; onClicked: root.openTools("evolution") }
                        AppButton { text: "Project evolution"; onClicked: root.openTools("project") }
                    }
                }
                Repeater {
                    model: root.tab === "Evolution" ? SPSResearch.timeline.slice(-20).reverse() : []
                    delegate: Copy {
                        required property var modelData
                        text: modelData.utc + "   " + modelData.kind + "   " + modelData.status
                    }
                }
            }
        }
    }
}
