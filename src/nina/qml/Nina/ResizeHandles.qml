import QtQuick

// Edge/corner resize handles for the frameless window.
Item {
    id: root
    property var win
    readonly property int m: 6
    visible: win && win.visibility !== Window.Maximized
    component Handle: MouseArea {
        property int edges: 0
        hoverEnabled: true
        onPressed: if (root.win) root.win.startSystemResize(edges)
    }
    Handle { edges: Qt.LeftEdge; width: root.m; anchors { left: parent.left; top: parent.top; bottom: parent.bottom; topMargin: root.m; bottomMargin: root.m } cursorShape: Qt.SizeHorCursor }
    Handle { edges: Qt.RightEdge; width: root.m; anchors { right: parent.right; top: parent.top; bottom: parent.bottom; topMargin: root.m; bottomMargin: root.m } cursorShape: Qt.SizeHorCursor }
    Handle { edges: Qt.TopEdge; height: root.m; anchors { top: parent.top; left: parent.left; right: parent.right; leftMargin: root.m; rightMargin: root.m } cursorShape: Qt.SizeVerCursor }
    Handle { edges: Qt.BottomEdge; height: root.m; anchors { bottom: parent.bottom; left: parent.left; right: parent.right; leftMargin: root.m; rightMargin: root.m } cursorShape: Qt.SizeVerCursor }
    Handle { edges: Qt.LeftEdge | Qt.TopEdge; width: root.m; height: root.m; anchors { left: parent.left; top: parent.top } cursorShape: Qt.SizeFDiagCursor }
    Handle { edges: Qt.RightEdge | Qt.TopEdge; width: root.m; height: root.m; anchors { right: parent.right; top: parent.top } cursorShape: Qt.SizeBDiagCursor }
    Handle { edges: Qt.LeftEdge | Qt.BottomEdge; width: root.m; height: root.m; anchors { left: parent.left; bottom: parent.bottom } cursorShape: Qt.SizeBDiagCursor }
    Handle { edges: Qt.RightEdge | Qt.BottomEdge; width: root.m; height: root.m; anchors { right: parent.right; bottom: parent.bottom } cursorShape: Qt.SizeFDiagCursor }
}
