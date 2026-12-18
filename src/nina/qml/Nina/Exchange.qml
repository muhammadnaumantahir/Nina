import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: panel
    property string reviewText: ""
    property string result: ""
    function submit(path) { result=Planner.confirm(path); reviewText="" }
    Dialogs.FileDialog {
        id: save
        fileMode: Dialogs.FileDialog.SaveFile
        defaultSuffix: "ics"
        nameFilters: ["Calendar (*.ics)"]
        onAccepted: panel.submit(selectedFile.toString())
    }
    Segmented {
        id: mode
        options: [{label:"Email",value:"Email"},{label:"Calendar",value:"Calendar"}]
        current: "Email"
        enabled: !panel.reviewText
        onPicked: function(v){current=v; panel.result=""}
    }
    ColumnLayout {
        Layout.fillWidth: true
        enabled: !panel.reviewText
        RowLayout {
            TextBox { id: address; Layout.fillWidth: true; accessibleName: "Recipient"; placeholder: mode.current==="Email" ? "Recipient email" : "Attendee email (optional)" }
            TextBox { id: title; Layout.fillWidth: true; accessibleName: "Title"; placeholder: mode.current==="Email" ? "Subject" : "Event title" }
        }
        RowLayout {
            visible: mode.current==="Calendar"
            TextBox { id: start; accessibleName:"Start time"; placeholder:"YYYY-MM-DD HH:MM (local)" }
            SpinBox { id: minutes; from:1; to:1440; value:30; editable:true; Accessible.name:"Minutes" }
            Text { text:"minutes"; color:Theme.t2 }
        }
        ScrollView {
            Layout.fillWidth: true; Layout.preferredHeight: 95
            TextArea { id: body; placeholderText:"Details"; color:Theme.t1; placeholderTextColor:Theme.t3; wrapMode:TextEdit.Wrap; background:Rectangle { color: Theme.input; radius:8 } }
        }
        AppButton { text:"Review "+mode.current.toLowerCase(); onClicked: {panel.result=""; panel.reviewText=Planner.review(mode.current,address.text,title.text,body.text,start.text,minutes.value)} }
    }
    Text { Layout.fillWidth:true; text:panel.reviewText || panel.result; textFormat:Text.PlainText; wrapMode:Text.Wrap; color:Theme.t1; visible:!!text }
    RowLayout {
        visible: !!panel.reviewText
        AppButton { text:"Edit"; onClicked:panel.reviewText="" }
        AppButton { primary:true; text:mode.current==="Email" ? "Open mail draft" : "Save calendar file"; onClicked: if(mode.current==="Email") panel.submit(""); else save.open() }
    }
}
