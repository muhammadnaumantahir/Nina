import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Nina

ApplicationWindow {
    id: win
    DesktopPanel {
        id: desktopPanel
        tools: DesktopTools
        assistant: Assistant
        host: review
        useHost: win.active && !win.onboarding
    }
    ToolHub { id: review; panel: desktopPanel }
    property string returnPage: "home"
    function workspace(tab) {
        returnPage = page
        toolTab = tab
        page = "tools"
    }
    function research() {
        returnPage = page
        page = "spsResearch"
    }
    property bool trayReady: false
    onClosing: function(event) {
        if (review.visible) desktopPanel.dismiss()
        desktopPanel.close()
        if (trayReady && DesktopTools.options.flags.background) {
            event.accepted = false
            win.hide()
        }
    }
    Companion { tools: DesktopTools; assistant: Assistant; enabledView: !win.onboarding }
    Shortcut {
        sequence: "Ctrl+Shift+D"
        enabled: !review.visible && !win.onboarding
        onActivated: DesktopTools.route("desktop tools")
    }
    width: 1280
    height: 800
    minimumWidth: 960
    minimumHeight: 640
    visible: true
    title: "Nina"
    color: Theme.bg0
    // The Windows frame gives maximized windows the monitor's taskbar-aware work area.
    readonly property bool nativeFrame: Qt.platform.os === "windows"
    flags: nativeFrame ? Qt.Window : Qt.Window | Qt.FramelessWindowHint

    property string page: "home"
    onPageChanged: if (page !== "home") Wake.setActive(false)
    onActiveChanged: if (!active && Wake.active) Wake.setActive(false)
    onOnboardingChanged: if (onboarding && Wake.active) Wake.setActive(false)
    property string toolTab: "inspect"
    property string settingsTab: "voice"
    property string chatDraft: ""
    property int draftConversationId: -1

    function openSettings(tab) {
        settingsTab = tab
        if (page === "settings" && !onboarding && pageLoader.item) pageLoader.item.tab = tab
        else page = "settings"
    }

    Connections {
        target: Conversations
        function onCurrentChanged() {
            if (win.draftConversationId !== Conversations.currentId) {
                win.chatDraft = ""
                win.draftConversationId = Conversations.currentId
                if (win.page === "home" && !win.onboarding && pageLoader.item)
                    pageLoader.item.clearDraft()
            }
        }
    }
    readonly property bool compact: width < 1100
    // Nina Core is a full-window walkthrough with its own way back.
    readonly property bool fullPage: page === "core" || page === "graph"
    readonly property bool onboarding: !Settings.values["general.onboardingDone"]
    readonly property var titles: ({ voice: "Voice", home: "Chat", core: "Nina Core", tools: "Workspace", memory: "Memory and brain", history: "All chats", graph: "Code Graph", spsResearch: "Research evidence", settings: "Settings" })
    readonly property bool subPage: ["tools", "memory", "spsResearch"].indexOf(page) >= 0

    Component.onCompleted: {
        draftConversationId = Conversations.currentId
        Assistant.start()
    }

    Rectangle { anchors.fill: parent; color: Theme.bg0 }

    Component { id: voiceComp; VoiceScreen { onBack: win.page = "home"; onSetup: win.openSettings("voice") } }
    Sidebar {
        id: sidebar
        visible: !win.onboarding && !win.fullPage
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
        page: win.page
        compact: win.compact
        onNavigate: function (p) {
            if (p === "settings") win.openSettings("voice")
            else { win.toolTab = "inspect"; win.page = p }
        }
        onNewChat: { win.page = "home"; pageLoader.item.startNewChat() }
        onOpenChat: function (id) { Conversations.open(id); win.page = "home" }
    }

    Item {
        id: content
        anchors { left: sidebar.visible ? sidebar.right : parent.left; right: parent.right; top: parent.top; bottom: parent.bottom }

        AppButton {
            id: backToSettings
            visible: win.subPage
            anchors { left: parent.left; leftMargin: 24; top: parent.top; topMargin: bar.height + 8 }
            implicitHeight: 32
            text: "← " + (win.page === "memory" ? "Settings" : win.titles[win.returnPage])
            onClicked: { if (win.page === "memory") win.openSettings(win.settingsTab); else win.page = win.returnPage }
        }
        Loader {
            id: pageLoader
            objectName: "pageLoader"
            anchors { fill: parent; topMargin: bar.height + (win.subPage ? 44 : 0) }
            sourceComponent: win.onboarding ? onboardingComp : win.page === "voice" ? voiceComp : win.page === "home" ? homeComp : win.page === "core" ? coreComp : win.page === "graph" ? graphComp : win.page === "memory" ? memoryComp : win.page === "tools" ? toolsComp : win.page === "history" ? historyComp : win.page === "spsResearch" ? spsResearchComp : win.page === "settings" ? settingsComp : placeholderComp
        }
        TitleBar {
            id: bar
            win: win
            nativeFrame: win.nativeFrame
            height: win.nativeFrame ? 0 : Theme.topBarHeight
            anchors { left: parent.left; right: parent.right; top: parent.top }
        }
    }
    Component {
        id: onboardingComp
        OnboardingScreen { onModelSetupRequested: win.openSettings("ai") }
    }
    Component {
        id: homeComp
        HomeScreen {
            onInspect: win.workspace("inspect")
            initialDraft: win.chatDraft
            onDraftEdited: function (value) { win.chatDraft = value }
            onOpenModelSetup: win.openSettings("ai")
            onOpenVoiceSettings: win.openSettings("voice")
        }
    }
    Component {
        id: historyComp
        HistoryScreen {
            onOpenConversation: function (id) { Conversations.open(id); win.page = "home" }
        }
    }
    Component {
        id: toolsComp
        ToolsScreen { initialTab: win.toolTab }
    }
    Component {
        id: coreComp
        NinaCoreScreen {
            onBack: win.page = "home"
            onWorkspace: win.workspace("developer")
            onEvidence: win.research()
        }
    }
    Component {
        id: graphComp
        NinaCoreScreen { tab: 2; onBack: win.page = "home"; onWorkspace: win.workspace("developer"); onEvidence: win.research() }
    }
    Component {
        id: memoryComp
        CoreScreen {
            onOpenTools: function(tab) { win.workspace(tab) }
            onOpenModels: win.openSettings("ai")
        }
    }
    Component {
        id: spsResearchComp
        ResearchDashboard {}
    }
    Component {
        id: settingsComp
        SettingsScreen {
            tab: win.settingsTab
            onOpenPage: function (name) {
                win.settingsTab = tab
                if (name === "permissions") {
                    DesktopTools.showPanel()
                    desktopPanel.preferences = true
                } else win.page = name
            }
        }
    }
    Component {
        id: placeholderComp
        PlaceholderScreen { title: win.titles[win.page] }
    }

    // keyboard model (spec: Space talk · Esc stop · Ctrl+K type)
    Shortcut {
        sequence: "Space"
        enabled: !review.visible && win.page === "home" && !win.onboarding && !Assistant.voicePreviewOnly
                 && (!win.activeFocusItem || !(win.activeFocusItem instanceof Control
                    || win.activeFocusItem instanceof NavItem || win.activeFocusItem instanceof AppButton))
                 && !(win.activeFocusItem && (win.activeFocusItem instanceof TextInput || win.activeFocusItem instanceof TextEdit))
        onActivated: Assistant.toggleMicrophone()
    }
    Shortcut {
        sequence: "Escape"
        enabled: !review.visible
        onActivated: {
            if (Wake.active) Wake.setActive(false)
            if (Assistant.state === "listening" || Assistant.state === "thinking") Assistant.cancel()
            else if (Assistant.state === "speaking") Assistant.stopSpeaking()
            else if (Assistant.state === "error") Assistant.dismissError()
        }
    }
    Shortcut {
        sequence: "Ctrl+K"
        enabled: !review.visible && !win.onboarding
        onActivated: { win.page = "home"; if (pageLoader.item && pageLoader.item.focusInput) pageLoader.item.focusInput() }
    }

    Shortcut {
        sequence: "Ctrl+N"
        enabled: !review.visible && !win.onboarding && (Assistant.state === "idle" || Assistant.state === "error")
        onActivated: { win.page = "home"; pageLoader.item.startNewChat() }
    }

    Rectangle {
        id: reminder
        visible: !!Planner.alert.id && !win.onboarding
        z: 80
        anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
        width: Math.min(620, win.width-60)
        height: alertRow.implicitHeight + 28
        color: Theme.s1; radius: 16; border.color: Theme.cyan
        RowLayout {
            id: alertRow
            anchors { fill: parent; margins: 14 }
            Text {
                Layout.fillWidth: true
                text: (Planner.alert.due || "") + "\n" + (Planner.alert.title || "")
                color: Theme.t1; textFormat: Text.PlainText; font.family: Theme.fontUi
                wrapMode: Text.Wrap; maximumLineCount: 4; elide: Text.ElideRight
            }
            AppButton { text: "Snooze 10 min"; onClicked: Planner.change(Planner.alert.id,"snooze") }
            AppButton { text: "Dismiss"; onClicked: Planner.change(Planner.alert.id,"dismiss") }
            AppButton { text: "Done"; primary: true; onClicked: Planner.change(Planner.alert.id,"complete") }
        }
    }

    ResizeHandles { anchors.fill: parent; win: win; z: 100 }
}
