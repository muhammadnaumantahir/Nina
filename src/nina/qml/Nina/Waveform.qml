import QtQuick

// Audio waveform. mode "live": scrolling input level. mode "playback": static
// envelope with a played portion (progress 0..1).
Item {
    id: root
    property string mode: "live"
    property int bars: 64
    property real level: 0
    property real progress: 0
    property bool running: true
    property color accent: Theme.cyan
    property color accent2: Theme.cyan
    property var values: []
    implicitHeight: 52
    implicitWidth: bars * 7

    function envelope(i) {
        var x = i / bars
        return 0.25 + 0.75 * Math.pow(Math.sin(Math.PI * x), 0.8)
    }
    function playbackValue(i) {
        var v = 0.18 + 0.82 * Math.abs(Math.sin(i * 0.41 + 4.1) * Math.sin(i * 0.13 + 8.6) + 0.35 * Math.sin(i * 1.3 + 4.1))
        return Math.min(1, v) * envelope(i)
    }
    Component.onCompleted: {
        var a = []
        for (var i = 0; i < bars; i++) a.push(mode === "live" ? 0.06 : playbackValue(i))
        values = a
    }
    Timer {
        interval: 50
        running: root.running && root.mode === "live" && root.visible
        repeat: true
        onTriggered: {
            var a = root.values.slice(1)
            var jitter = 0.6 + 0.4 * Math.abs(Math.sin(Date.now() / 90))
            a.push(Math.max(0.06, root.level * jitter))
            root.values = a
        }
    }
    Row {
        anchors.fill: parent
        spacing: (root.width - root.bars * 3) / Math.max(1, root.bars - 1)
        Repeater {
            model: root.bars
            Rectangle {
                width: 3
                radius: 1.5
                anchors.verticalCenter: parent.verticalCenter
                height: Math.max(4, root.height * (root.values[index] !== undefined ? root.values[index] : 0.06))
                color: root.mode === "live" ? root.accent
                     : (index / root.bars < root.progress ? Qt.tint(root.accent, Qt.rgba(root.accent2.r, root.accent2.g, root.accent2.b, index / root.bars)) : "#2A3448")
                Behavior on height { NumberAnimation { duration: 60 } }
            }
        }
    }
}
