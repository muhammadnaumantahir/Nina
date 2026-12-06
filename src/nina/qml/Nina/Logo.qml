import QtQuick
import QtQuick.Shapes

// Nina logomark: an "N" drawn as one continuous ribbon, echoing the visualization.
Item {
    id: root
    property real size: 36
    implicitWidth: size
    implicitHeight: size
    Shape {
        width: 40; height: 40
        scale: root.size / 40
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {  // translucent echo ribbon
            strokeWidth: 2.2; fillColor: "transparent"; capStyle: ShapePath.RoundCap
            strokeColor: Qt.rgba(0.6, 0.53, 1, 0.45)
            PathSvg { path: "M9.6 34.6 V15.6 C9.6 11.1 13.6 10.1 16.1 14.1 L19.6 20.6 C21.6 24.6 25.6 33.1 25.6 27.6 V8.6" }
        }
        ShapePath {
            strokeWidth: 4.4; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            strokeColor: Theme.cyan
            PathSvg { path: "M12 33 V14 C12 9.5 16 8.5 18.5 12.5 L22 19 C24 23 28 31.5 28 26 V7" }
        }
        Rectangle { x: 25.8; y: 4.6; width: 4.4; height: 4.4; radius: 2.2; color: "#E6FBFF" }
    }
}
