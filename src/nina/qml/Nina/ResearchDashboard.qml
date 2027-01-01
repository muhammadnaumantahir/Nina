import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: root
    objectName: "spsResearchDashboard"
    property string destination: "journey"
    readonly property var detail: SPSResearch.detail
    readonly property var comparison: SPSResearch.comparison
    Component.onCompleted: SPSResearch.refresh()
    function percentage(value) { return value === null || value === undefined ? "N/A" : (100*value).toFixed(1)+"%" }

    component Copy: Text {
        color: Theme.t2
        font.family: Theme.fontUi
        font.pixelSize: 13
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }
    component Heading: Copy {
        color: Theme.t1
        font.family: Theme.fontDisplay
        font.pixelSize: 20
        font.weight: Font.DemiBold
    }
    component Panel: Rectangle {
        color: Theme.s1
        radius: Theme.radiusCard
        border.color: Theme.line1
    }
    component Evidence: TextArea {
        readOnly: true
        selectByMouse: true
        textFormat: TextEdit.PlainText
        wrapMode: TextEdit.WrapAnywhere
        color: Theme.t1
        font.family: "monospace"
        font.pixelSize: 12
        background: Rectangle { radius: 8; color: Theme.input }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            Heading { Layout.fillWidth: true; text: "SPS Research Dashboard"; font.pixelSize: 26 }
            Copy { text: SPSResearch.activeCount < 0 ? "Baseline not frozen" : SPSResearch.activeCount + " active capabilities"; color: Theme.cyan }
            AppButton { text: "Refresh evidence"; onClicked: SPSResearch.refresh() }
        }
        Segmented {
            id: navigation
            Layout.fillWidth: true
            current: root.destination
            options: [
                { label: "Evolution Journey", value: "journey" },
                { label: "Capabilities", value: "capabilities" },
                { label: "Code Graph", value: "graph" },
                { label: "Experiments & Evaluation", value: "experiments" }
            ]
            onPicked: function(v) {
                root.destination = v
                if (v === "graph") SPSResearch.graphSide(root.comparison.after ? "after" : "live")
            }
        }
        Copy { Layout.fillWidth: true; visible: !!SPSResearch.error; color: Theme.err; text: SPSResearch.error }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: root.destination === "journey"
            spacing: 12
            Panel {
                Layout.preferredWidth: Math.min(295, root.width * 0.33)
                Layout.fillHeight: true
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 12
                    Heading { text: "Revision timeline" }
                    Copy { Layout.fillWidth: true; text: "No frozen research baseline yet. Use Nina Core → Workspace → Tasks → Prioritize tasks."; visible: !SPSResearch.timeline.length }
                    ListView {
                        id: timeline
                        Layout.fillWidth: true; Layout.fillHeight: true
                        clip: true
                        model: SPSResearch.timeline
                        ScrollBar.vertical: ScrollBar {}
                        delegate: ItemDelegate {
                            id: eventRow
                            required property var modelData
                            width: ListView.view.width
                            implicitHeight: 66
                            highlighted: SPSResearch.selected === modelData.event_id
                            onClicked: SPSResearch.selectEvent(modelData.event_id)
                            contentItem: Column {
                                spacing: 4
                                Copy { width: parent.width; text: eventRow.modelData.kind; color: eventRow.highlighted ? Theme.cyan : Theme.t1; font.weight: Font.DemiBold }
                                Copy { width: parent.width; text: eventRow.modelData.utc.split("T")[0] + "  ·  " + (eventRow.modelData.status || "Recorded"); elide: Text.ElideRight; wrapMode: Text.NoWrap }
                            }
                            background: Rectangle { radius: 9; color: eventRow.highlighted ? Theme.s3 : (eventRow.hovered ? Theme.s2 : "transparent") }
                        }
                    }
                }
            }
            Panel {
                Layout.fillWidth: true; Layout.fillHeight: true
                ScrollView {
                    anchors.fill: parent; anchors.margins: 14
                    contentWidth: availableWidth
                    clip: true
                    ColumnLayout {
                        width: parent.width
                        spacing: 12
                        Heading { Layout.fillWidth: true; text: root.detail.title || "Select an event"; font.pixelSize: 25 }
                        Copy { Layout.fillWidth: true; text: root.detail.utc || "" }
                        Copy { Layout.fillWidth: true; text: root.detail.summary || "A recorded event opens its trace and supporting evidence."; color: Theme.t1 }
                        Repeater {
                            model: ["why", "what", "when", "how"]
                            ColumnLayout {
                                required property string modelData
                                Layout.fillWidth: true
                                visible: !!root.detail[modelData]
                                Heading { text: modelData.charAt(0).toUpperCase() + modelData.slice(1); color: Theme.cyan; font.pixelSize: 15 }
                                Copy { Layout.fillWidth: true; text: root.detail[modelData] || ""; wrapMode: Text.WrapAnywhere }
                            }
                        }
                        AppButton {
                            text: "Compare source and code graph"
                            visible: !!root.comparison.after
                            onClicked: { root.destination = "graph"; SPSResearch.graphSide("after") }
                        }
                        Copy { Layout.fillWidth: true; visible: !!root.detail.run; text: "Run " + (root.detail.run || "") + "\nEvent " + (root.detail.event || ""); wrapMode: Text.WrapAnywhere }
                        AppButton { visible: !!root.detail.experimentEvent && root.detail.event !== root.detail.experimentEvent; text: "Back to scenario result"; onClicked: SPSResearch.selectEvent(root.detail.experimentEvent) }
                        Repeater {
                            model: root.detail.linkedEvidence || []
                            AppButton {
                                required property var modelData
                                text: "Inspect " + modelData.kind
                                onClicked: SPSResearch.selectTrialEvent(root.detail.experimentEvent, modelData.event_id)
                            }
                        }
                        AppButton { id: reveal; text: raw.visible ? "Hide supporting evidence" : "Inspect supporting evidence"; visible: !!root.detail.evidence; onClicked: raw.visible = !raw.visible }
                        ColumnLayout {
                            id: raw; Layout.fillWidth: true; visible: false
                            Heading { text: "Verification and linked framework evidence" }
                            Evidence { Layout.fillWidth: true; text: [root.detail.verification, root.detail.requirements, root.detail.decision, root.detail.evidence].filter(Boolean).join("\n\n") }
                            Heading { visible: !!root.detail.statusPatch; text: "Reviewed STATUS patch" }
                            Evidence { visible: !!root.detail.statusPatch; Layout.fillWidth: true; text: root.detail.statusPatch || "" }
                        }
                    }
                }
            }
        }

        Panel {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: root.destination === "capabilities"
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 14
                Heading { text: "Capability catalogue" }
                TextBox { id: search; Layout.fillWidth: true; placeholder: "Search ID, intent, revision, or component" }
                RowLayout {
                    Layout.fillWidth: true
                    Select { id: origin; Layout.fillWidth: true; placeholder: "Origin"; current: ""; options: ["","baseline","generated"].map(v => ({label:v || "All origins",value:v})); onPicked: function(v) { current=v } }
                    Select { id: status; Layout.fillWidth: true; placeholder: "Lifecycle"; current: ""; options: ["","active","tested","superseded","reverted","rejected"].map(v=>({label:v || "All statuses",value:v})); onPicked: function(v) { current=v } }
                    Select { id: operation; Layout.fillWidth: true; placeholder: "Operation"; current: ""; options: ["","baseline","create","improve","repair"].map(v=>({label:v || "All operations",value:v})); onPicked: function(v) { current=v } }
                    TextBox { id: version; Layout.preferredWidth: 95; placeholder:"Version" }
                }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    // Dependency on the timeline forces reevaluation after refresh.
                    model: SPSResearch.timeline.length ? SPSResearch.capabilities(search.text, origin.current, status.current, operation.current, version.text.trim()) : []
                    ScrollBar.vertical: ScrollBar {}
                    delegate: ItemDelegate {
                        id: capRow
                        required property var modelData
                        width: ListView.view.width
                        implicitHeight: 90
                        onClicked: { SPSResearch.selectEvent(modelData.event_id); root.destination = "journey" }
                        contentItem: Column {
                            spacing: 4
                            Copy { width: parent.width; color: Theme.t1; text: capRow.modelData.capability_id + "     v" + capRow.modelData.version + "  ·  " + capRow.modelData.lifecycle; font.weight: Font.DemiBold }
                            Copy { width: parent.width; text: capRow.modelData.intent + " · " + capRow.modelData.owner; elide:Text.ElideRight; wrapMode:Text.NoWrap }
                            Copy { width: parent.width; text: capRow.modelData.origin + " · " + capRow.modelData.operation + " · " + capRow.modelData.revision_id.slice(0,14) + " · " + capRow.modelData.verification_contract; color: Theme.cyan; elide:Text.ElideRight; wrapMode:Text.NoWrap }
                            Copy { width: parent.width; text: "Introduced " + capRow.modelData.introduced.split("T")[0] + (capRow.modelData.parent_revision_id ? " · Parent " + capRow.modelData.parent_revision_id.slice(0,14) : "") + (capRow.modelData.current_revision ? " · Active " + capRow.modelData.current_revision.slice(0,14) : ""); elide:Text.ElideRight; wrapMode:Text.NoWrap }
                        }
                        background: Rectangle { radius: 8; color: capRow.hovered ? Theme.s2 : "transparent" }
                    }
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: root.destination === "graph"
            RowLayout {
                Layout.fillWidth: true
                Copy { Layout.fillWidth: true; text: root.detail.title ? "Selected: " + root.detail.title : "Live code index" }
                AppButton { text: "Before"; enabled: !!root.comparison.before; onClicked: SPSResearch.graphSide("before") }
                AppButton { text: "After"; enabled: !!root.comparison.after; onClicked: SPSResearch.graphSide("after") }
                AppButton { text: "Live index"; onClicked: SPSResearch.graphSide("live") }
            }
            Copy {
                Layout.fillWidth: true
                visible: !!root.comparison.counts
                text: root.comparison.counts ? "Modules: " + root.comparison.counts.modules.added + " added / " + root.comparison.counts.modules.modified + " modified / " + root.comparison.counts.modules.removed + " removed / " + root.comparison.counts.modules.unchanged + " unchanged" : ""
                color: Theme.cyan
            }
            Copy {
                Layout.fillWidth: true
                visible: !!root.comparison.counts
                text: root.comparison.counts ? ["components","symbols","dependencies"].map(k => k + ": " + root.comparison.counts[k].added + " added / " + root.comparison.counts[k].modified + " modified / " + root.comparison.counts[k].removed + " removed").join("  ·  ") : ""
                font.pixelSize: 12
            }
            Loader {
                Layout.fillWidth: true
                Layout.fillHeight: true
                active: root.destination === "graph"
                sourceComponent: CodeGraphScreen {}
            }
            Panel {
                Layout.fillWidth: true
                Layout.preferredHeight: 180
                visible: !!root.comparison.changes && ["files","modules","components","symbols","dependencies"].some(k=>root.comparison.changes[k].length)
                RowLayout {
                    anchors.fill: parent; anchors.margins: 10
                    ColumnLayout {
                        Layout.preferredWidth: Math.min(290, root.width * 0.31)
                        Layout.fillHeight: true
                        Select {
                            id: deltaKind
                            Layout.fillWidth: true
                            current: "files"
                            options: ["files","modules","components","symbols","dependencies"].map(v=>({value:v,label:v.charAt(0).toUpperCase()+v.slice(1)}))
                            onPicked: function(v) { current=v }
                        }
                        ListView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        model: root.comparison.changes ? root.comparison.changes[deltaKind.current] : []
                        clip: true
                        ScrollBar.vertical: ScrollBar {}
                        delegate: ItemDelegate {
                            id: fileRow
                            required property var modelData
                            width: ListView.view.width
                            text: modelData.status + " · " + modelData.name
                            onClicked: if (deltaKind.current === "files") SPSResearch.inspectSource(modelData.name)
                            contentItem: Copy { text: fileRow.text; elide: Text.ElideMiddle; wrapMode: Text.NoWrap }
                        }
                    }
                    }
                    ScrollView {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        Evidence { text: SPSResearch.sourceDiff || "Select a changed source file to inspect its real diff." }
                    }
                }
            }
        }

        Panel {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: root.destination === "experiments"
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 14
                Heading { text: "Experiments & Evaluation" }
                Copy { Layout.fillWidth: true; visible: !SPSResearch.experiments.length; text: "No recorded scenario results. Planned S1–S6 are not measured outcomes." }
                Copy { Layout.fillWidth: true; visible: SPSResearch.experiments.length > 0; text: "Fixture test doubles are not live model evidence. Counts describe the locked six objectives, not thesis validity." }
                ScrollView {
                    Layout.fillWidth: true
                    Layout.preferredHeight: Math.min(280, root.height * 0.42)
                    visible: SPSResearch.evaluation.length > 0
                    contentWidth: availableWidth
                    clip: true
                    ColumnLayout {
                        width: parent.width
                        Repeater {
                            model: SPSResearch.evaluation
                            ColumnLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                Heading { font.pixelSize: 16; text: modelData.mode + " · " + modelData.execution }
                                Copy { Layout.fillWidth: true; text: modelData.successes + " / " + modelData.runs + " objectives passed  ·  " + modelData.mean_ms.toFixed(0) + " ms mean"; color: Theme.t1 }
                                Rectangle {
                                    Layout.fillWidth: true; implicitHeight: 5; radius: 2; color: Theme.s3
                                    Rectangle { width: parent.width * modelData.success_rate; height: parent.height; radius: 2; color: Theme.cyan }
                                }
                                Copy { Layout.fillWidth: true; text: "Candidate failure " + root.percentage(modelData.candidate_failure_rate) + " (non-injected " + root.percentage(modelData.noninjected_failure_rate) + ")  ·  Rollback " + root.percentage(modelData.rollback_success_rate) + "  ·  Stability " + root.percentage(modelData.stability_rate) }
                                Copy { Layout.fillWidth: true; text: "Traceability " + modelData.traceability_checks + "/" + modelData.traceability_total + "  ·  " + modelData.scenarios.map(s => s.scenario + " " + s.successes + "/" + s.runs).join("  |  ") }
                                Copy { Layout.fillWidth: true; text: "Scoped principle checks: " + Object.keys(modelData.principle_criteria).sort().map(k => k + " " + modelData.principle_criteria[k].met + "/" + modelData.principle_criteria[k].evaluated).join("  ·  ") }
                            }
                        }
                    }
                }
                ListView {
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    model: SPSResearch.experiments
                    spacing: 6
                    ScrollBar.vertical: ScrollBar {}
                    delegate: ItemDelegate {
                        id: experimentRow
                        required property var modelData
                        width: ListView.view.width
                        implicitHeight: 62
                        background: Rectangle { radius: 8; color: experimentRow.hovered ? Theme.s3 : Theme.s2 }
                        onClicked: { SPSResearch.selectEvent(modelData.event_id); root.destination = "journey" }
                        contentItem: Column {
                            spacing: 4
                            Copy { text: experimentRow.modelData.scenario + " · " + experimentRow.modelData.mode + " · " + (experimentRow.modelData.passed ? "PASS" : "FAIL"); color: experimentRow.modelData.passed ? Theme.ok : Theme.err }
                            Copy { text: experimentRow.modelData.execution + " · Trial " + experimentRow.modelData.repetition + " · " + experimentRow.modelData.elapsed_ms.toFixed(1) + " ms" }
                        }
                    }
                }
            }
        }
    }
}
