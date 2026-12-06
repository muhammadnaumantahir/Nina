import QtQuick
import QtQuick.Shapes

Item {
    id: root
    property string name: ""
    property real size: 20
    property color color: Theme.t1
    property real strokeWidth: 1.6
    readonly property bool filled: name === "stop" || name === "pause" || name === "play"
    implicitWidth: size
    implicitHeight: size

    Shape {
        width: 24
        height: 24
        scale: root.size / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: root.filled ? "transparent" : root.color
            fillColor: root.filled ? root.color : "transparent"
            strokeWidth: root.strokeWidth
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: IconPaths.get(root.name) }
        }
    }
}
