import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs

ColumnLayout {
    id: panel
    spacing: 12
    Dialogs.FileDialog {
        id: picker
        nameFilters: ["Local sources (*.txt *.md *.csv *.py)"]
        onAccepted: Research.add(selectedFile)
    }
    Text { text:"Local knowledge"; color:Theme.t1; font.family:Theme.fontDisplay; font.pixelSize:24 }
    Text {
        Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.t2
        text:"Nina stores a searchable plain-text copy on this PC. Ask sends up to four matches and their paths to your selected local server."
    }
    AppButton { text:"Add source"; onClicked:picker.open() }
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
        AppButton { text:"Search"; enabled:!!query.text.trim(); onClicked:Research.search(query.text,false) }
        AppButton { text:Research.state.busy ? "Cancel":"Ask local AI"; primary:true; enabled:!!query.text.trim(); onClicked:if(Research.state.busy) Research.clear(); else Research.search(query.text,true) }
    }
    TextEdit {
        Layout.fillWidth:true; readOnly:true; selectByMouse:true; wrapMode:TextEdit.Wrap
        color:Theme.t1; textFormat:TextEdit.PlainText; text:Research.state.output
    }
}
