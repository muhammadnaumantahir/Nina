import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Nina

ApplicationWindow {
    id: win
    width: 1280
    height: 800
    minimumWidth: 960
    minimumHeight: 640
    visible: true
    title: "Nina"
    color: Theme.bg0
    flags: Qt.Window | Qt.FramelessWindowHint

    property string page: "home"
    readonly property bool compact: width < 1280
    readonly property bool onboarding: !Settings.values["general.onboardingDone"]
    readonly property var titles: ({ home: "Home", conversations: "Conversations", history: "History", graph: "Code Graph", settings: "Settings" })

    Component.onCompleted: Assistant.start()

    Rectangle { anchors.fill: parent; color: Theme.bg0 }

    Sidebar {
        id: sidebar
        visible: !win.onboarding
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        page: win.page
        compact: win.compact
        onNavigate: function (p) { win.page = p }
    }

    Item {
        id: content
        anchors { left: win.onboarding ? parent.left : sidebar.right; right: parent.right; top: parent.top; bottom: parent.bottom }

        Loader {
            id: pageLoader
            objectName: "pageLoader"
            anchors { fill: parent; topMargin: Theme.topBarHeight - 8 }
            sourceComponent: win.onboarding ? onboardingComp : win.page === "home" ? homeComp : win.page === "conversations" ? conversationsComp : win.page === "history" ? historyComp : win.page === "graph" ? graphComp : win.page === "settings" ? settingsComp : placeholderComp
        }
        TitleBar {
            id: bar
            win: win
            anchors { left: parent.left; right: parent.right; top: parent.top }
            title: win.onboarding ? "Welcome" : win.titles[win.page]
        }
    }
    Component {
        id: onboardingComp
        OnboardingScreen {}
    }
    Component {
        id: homeComp
        HomeScreen {}
    }
    Component {
        id: conversationsComp
        ConversationsScreen {}
    }
    Component {
        id: historyComp
        HistoryScreen {
            onOpenConversation: function (id) { Conversations.open(id); win.page = "conversations" }
        }
    }
    Component {
        id: graphComp
        CodeGraphScreen {}
    }
    Component {
        id: settingsComp
        SettingsScreen {}
    }
    Component {
        id: placeholderComp
        PlaceholderScreen { title: win.titles[win.page] }
    }

    // keyboard model (spec: Space talk · Esc stop · Ctrl+K type)
    Shortcut {
        sequence: "Space"
        enabled: win.page === "home" && !win.onboarding && !Assistant.voicePreviewOnly
                 && !(win.activeFocusItem && (win.activeFocusItem instanceof TextInput || win.activeFocusItem instanceof TextEdit))
        onActivated: Assistant.toggleMicrophone()
    }
    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (Assistant.state === "listening" || Assistant.state === "thinking") Assistant.cancel()
            else if (Assistant.state === "speaking") Assistant.stopSpeaking()
            else if (Assistant.state === "error") Assistant.dismissError()
        }
    }
    Shortcut {
        sequence: "Ctrl+K"
        onActivated: { win.page = "home"; if (pageLoader.item && pageLoader.item.focusInput) pageLoader.item.focusInput() }
    }

    ResizeHandles { anchors.fill: parent; win: win; z: 100 }
}
