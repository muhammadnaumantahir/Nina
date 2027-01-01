import QtQuick
import QtQuick.Controls

// Host the same controls as the tray window, never a second approval surface.
Popup {
    id: review
    objectName: "actionReview"
    required property var panel
    parent: Overlay.overlay
    width: Math.min(570, parent.width - 32)
    height: Math.min(panel.preferences || panel.showHelp ? 560 : panel.shortcuts ? 420 : 370, parent.height - 64)
    x: Math.round((parent.width - width) / 2)
    y: Math.round((parent.height - height) / 2)
    padding: 0
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    onAboutToHide: {
        if (panel.stateData.pending || panel.stateData.busy || panel.tools.hasNext) panel.tools.stop()
        panel.preferences = false
    }
    palette: panel.palette
    background: Rectangle {
        color: Theme.bg1
        radius: Theme.radiusCard
        border.color: Theme.card
    }
    Overlay.modal: Rectangle { color: "#9902070e" }
}
