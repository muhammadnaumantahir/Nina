import QtQuick
import QtQuick.Shapes

// Soft radial colour wash behind the visualization (≤ 14% opacity, spec section 7).
Shape {
    id: root
    property color tint: Theme.cyan
    property real strength: 0.10
    preferredRendererType: Shape.GeometryRenderer
    Behavior on strength { NumberAnimation { duration: Theme.durState } }

    ShapePath {
        strokeColor: "transparent"
        fillGradient: RadialGradient {
            centerX: root.width * 0.5; centerY: root.height * 0.34
            focalX: centerX; focalY: centerY
            centerRadius: Math.max(root.width, root.height) * 0.55
            focalRadius: 0
            GradientStop { position: 0; color: Qt.rgba(root.tint.r, root.tint.g, root.tint.b, root.strength) }
            GradientStop { position: 1; color: "transparent" }
        }
        startX: 0; startY: 0
        PathLine { x: root.width; y: 0 }
        PathLine { x: root.width; y: root.height }
        PathLine { x: 0; y: root.height }
        PathLine { x: 0; y: 0 }
    }
    ShapePath {
        strokeColor: "transparent"
        fillGradient: RadialGradient {
            centerX: root.width * 0.95; centerY: 0
            focalX: centerX; focalY: centerY
            centerRadius: root.width * 0.4
            focalRadius: 0
            GradientStop { position: 0; color: Qt.rgba(0.6, 0.53, 1, 0.07) }
            GradientStop { position: 1; color: "transparent" }
        }
        startX: 0; startY: 0
        PathLine { x: root.width; y: 0 }
        PathLine { x: root.width; y: root.height }
        PathLine { x: 0; y: root.height }
        PathLine { x: 0; y: 0 }
    }
}
