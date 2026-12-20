import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: panel
    spacing: 12
    Dialogs.FileDialog {
        id: picker
        nameFilters: ["Local sources (*.txt *.md *.csv *.py *.pdf)"]
        onAccepted: Research.add(selectedFile)
    }
    Text { text:"Knowledge search"; color:Theme.t1; font.family:Theme.fontDisplay; font.pixelSize:24 }
    Text {
        Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.t2
        text:"Nina stores a searchable plain-text copy on this PC. Ask sends up to six matches and their paths to your selected local server."
    }
    property bool graph: true
    property bool online: false
    onVisibleChanged: if (!visible) online=false
    RowLayout {
        AppButton { text:"Add source"; onClicked:picker.open() }
        Toggle { checked:panel.graph; accessibleName:"Code Graph"; onToggled:function(v){panel.graph=v; Research.clear()} }
        Text { text:"Code Graph"; color:Theme.t1 }
        Toggle { checked:panel.online; accessibleName:"Wikipedia"; onToggled:function(v){panel.online=v; Research.clear()} }
        Text { text:"Wikipedia"; color:Theme.t1 }
    }
    Text { visible:panel.online; Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.cyan; text:"Search and Ask send the question to English Wikipedia. File contents stay out of this lookup." }
    Repeater {
        model:Research.state.sources
        RowLayout {
            id: sourceRow
            required property string modelData
            Layout.fillWidth:true
            Text { Layout.fillWidth:true; elide:Text.ElideMiddle; text:sourceRow.modelData; color:Theme.t1; textFormat:Text.PlainText }
            AppButton { text:"Refresh"; onClicked:Research.update(sourceRow.modelData,false) }
            AppButton { text:"Remove from index"; onClicked:Research.update(sourceRow.modelData,true) }
        }
    }
    RowLayout {
        TextBox { id: query; Layout.fillWidth:true; accessibleName:"Question"; placeholder:"Search your sources"; onTextChanged:if(panel.visible) Research.clear() }
        AppButton { text:"Search"; enabled:!!query.text.trim(); onClicked:Research.retrieve(query.text,false,panel.graph,panel.online) }
        AppButton { text:Research.state.busy ? "Cancel":"Ask local AI"; primary:true; enabled:!!query.text.trim(); onClicked:if(Research.state.busy) Research.clear(); else Research.retrieve(query.text,true,panel.graph,panel.online) }
    }
    TextEdit {
        Layout.fillWidth:true; readOnly:true; selectByMouse:true; wrapMode:TextEdit.Wrap
        color:Theme.t1; textFormat:TextEdit.PlainText; text:Research.state.output
    }
}
