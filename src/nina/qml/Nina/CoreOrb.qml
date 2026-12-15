import QtQuick

// Decorative, state-driven voice visual. It never drives capture or playback.
Item {
    id: root
    property string phase: "idle"
    property bool paused: false
    property bool muted: false
    property bool reduceMotion: false
    property real level: 0.0
    readonly property color accent: phase === "error" ? "#FF8C83"
        : phase === "thinking" ? "#FFCA83" : phase === "speaking" ? "#A0C4FF" : "#57E2FF"
    readonly property bool motionRunning: spin.running

    Accessible.ignored: true

    Canvas {
        id: dials
        anchors.fill: parent
        renderStrategy: Canvas.Immediate
        property real sweep: 0
        readonly property real energy: root.paused || (root.muted && root.phase === "listening") ? 0 : Math.max(0, Math.min(1, root.level))

        NumberAnimation on sweep {
            id: spin
            from: 0
            to: 1
            duration: root.phase === "thinking" ? 3000 : root.phase === "listening" ? 5000 : 14500
            running: root.visible && !root.reduceMotion && !root.paused && root.phase !== "error"
            loops: Animation.Infinite
        }
        Timer {
            interval: 33
            repeat: true
            running: spin.running
            onTriggered: dials.requestPaint()
        }
        onEnergyChanged: if (!spin.running) requestPaint()
        onAvailableChanged: if (available) requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections {
            target: root
            function onReduceMotionChanged() { dials.requestPaint() }
            function onAccentChanged() { dials.requestPaint() }
        }

        onPaint: {
            const c = getContext("2d")
            c.reset()
            if (width < 4 || height < 4) return
            c.clearRect(0, 0, width, height)
            c.translate(width * 0.5, height * 0.5)
            const u = Math.min(width / 300, height / 252)
            c.scale(u, u)
            const edge = width / (2 * u)
            const turn = (root.reduceMotion ? 0.07 : sweep) * 2 * Math.PI
            const ink = root.accent
            const tone = (alpha) => Qt.rgba(ink.r, ink.g, ink.b, alpha)
            const arc = (r, a, b, stroke, thickness) => {
                c.beginPath()
                c.arc(0, 0, r, a, b)
                c.strokeStyle = stroke
                c.lineWidth = thickness
                c.stroke()
            }
            const line = (x, y, x1, y1, stroke, thickness) => {
                c.beginPath()
                c.moveTo(x, y)
                c.lineTo(x1, y1)
                c.strokeStyle = stroke
                c.lineWidth = thickness
                c.stroke()
            }

            // Falloff and engraved axis lines behind the instrument.
            const aura = c.createRadialGradient(0, 0, 8, 0, 0, 124)
            aura.addColorStop(0, tone(0.28 + energy * 0.16))
            aura.addColorStop(0.45, tone(0.11))
            aura.addColorStop(0.77, tone(0.07 + energy * 0.06))
            aura.addColorStop(1, tone(0))
            c.fillStyle = aura
            c.fillRect(-125, -125, 250, 250)
            // Faint dot field makes the hard geometry read as a projected display.
            const dotEdge = Math.min(edge - 10, 345)
            for (let y = -100; y <= 100; y += 20) {
                for (let x = -Math.floor(dotEdge / 20) * 20; x <= dotEdge; x += 20) {
                    const radius = Math.sqrt(x*x + y*y)
                    if (radius < 126) continue
                    const fade = Math.max(0, 1 - Math.abs(x) / (dotEdge + 80))
                    c.fillStyle = tone(fade * 0.16)
                    c.fillRect(x, y, 1.25, 1.25)
                }
            }
            for (let side of [-1, 1]) {
                const end = Math.min(edge - 16, 344)
                if (end <= 135) continue
                line(side * 127, 0, side * (end - 26), 0, tone(0.23), 1)
                line(side * (end - 26), 0, side * (end - 17), -9, tone(0.46), 1)
                line(side * (end - 17), -9, side * end, -9, tone(0.46), 1)
                c.fillStyle = tone(0.65)
                c.fillRect(side * end - 1.5, -10.5, 3, 3)
                for (let x = 144; x < end - 37; x += 12) {
                    line(side * x, 5, side * x, 9, tone(0.21), 0.9)
                }
            }

            const tau = 2 * Math.PI
            arc(110, 0, tau, tone(0.19), 0.85)
            arc(96, 0, tau, tone(0.36), 1)
            arc(74, 0, tau, tone(0.24), 1)
            for (let i = 0; i < 72; i++) {
                const a = i * tau / 72 - Math.PI / 2
                const major = i % 6 === 0
                const r = major ? 114 : 112
                const r2 = major ? 121 : 115
                line(Math.cos(a) * r, Math.sin(a) * r,
                     Math.cos(a) * r2, Math.sin(a) * r2,
                     tone(major ? 0.56 : 0.25), major ? 1.25 : 0.9)
            }
            for (let i = 0; i < 4; i++) {
                const a = i * Math.PI / 2 + turn - 0.44
                arc(103, a, a + 0.8, tone(0.13 + energy * 0.15), 7)
                arc(103, a, a + 0.65, tone(i === 0 ? 0.88 : 0.52), 2.3)
                arc(84, -a, -a + 0.19, tone(i % 2 === 0 ? 0.74 : 0.38), 1.6)
            }

            // Glass body: slightly off-centre highlight, bright aperture rim.
            const glass = c.createRadialGradient(-16, -20, 2, 0, 0, 61)
            glass.addColorStop(0, "#1F4255")
            glass.addColorStop(0.54, "#0B1E2C")
            glass.addColorStop(1, "#070F1A")
            c.beginPath()
            c.arc(0, 0, 58, 0, tau)
            c.fillStyle = glass
            c.fill()
            arc(59, 0, tau, tone(0.68), 1.2)
            arc(63, 0, tau, tone(0.11), 5 + 12 * energy)
            arc(57, -2.59, -0.73, tone(0.94), 2)
            arc(57, 0.69, 2.46, tone(0.44), 1.4)
            c.fillStyle = tone(0.51)
            c.fillRect(-15, 33, 30, 1)
            c.fillStyle = tone(0.28)
            c.fillRect(-8, 38, 16, 1)
        }
    }

    Logo {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -height * 0.09
        size: Math.min(root.height / 252, root.width / 300) * 60
    }
}
