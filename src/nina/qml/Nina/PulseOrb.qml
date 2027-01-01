import QtQuick

// One bounded canvas shared by the chat and voice surfaces.
Canvas {
    id: orb
    property bool instrument: false
    readonly property bool still: !!Settings.values["general.reduceMotion"] || !!DesktopTools.options.flags.low_power
    property real phase: 0
    Timer {
        interval: orb.instrument ? 50 : 85
        repeat: true
        running: orb.visible && !orb.still && !!orb.Window.window && orb.Window.window.active
        onTriggered: {
            orb.phase += Assistant.state === "thinking" ? .052 : .022
            orb.requestPaint()
        }
    }
    onPaint: {
        const c = getContext("2d")
        c.reset()
        const r = Math.min(width,height)*.5
        if (r < 1) return
        c.translate(width/2,height/2)
        const glow = c.createRadialGradient(0,0,0,0,0,r)
        glow.addColorStop(0,"rgba(0,120,255,0.26)")
        glow.addColorStop(.72,"rgba(0,177,255,0.11)")
        glow.addColorStop(1,"rgba(0,144,255,0)")
        c.fillStyle = glow
        c.fillRect(-r,-r,2*r,2*r)
        const tau = Math.PI*2
        const energy = still ? 0 : Math.min(1,Assistant.level || 0)
        const radius = r*(.72+.07*energy)
        c.rotate(-.38)
        for (let j=0;j<54;j++) {
            const u = j/53
            c.beginPath()
            for (let i=0;i<=96;i++) {
                const a = i*tau/96
                const d = radius*(.84+.12*Math.sin(3*a+phase+u*4))
                const x = d*Math.cos(a)
                const y = d*(Math.sin(a)*(.24+.76*Math.abs(2*u-1))+
                    .38*Math.sin(2*a+phase+u*3)*Math.sin(u*Math.PI))
                if (!i) c.moveTo(x,y)
                else c.lineTo(x,y)
            }
            c.strokeStyle = Qt.rgba(.05,.43+.56*u,1,.35+.4*u)
            c.lineWidth = Math.max(.65,r/175)
            c.stroke()
        }
        if (!instrument) return
        c.rotate(phase*.35)
        for (let i=0;i<60;i++) {
            c.rotate(tau/60)
            c.fillStyle = i%5 ? "#20435e" : "#48ddff"
            c.fillRect(0,r*.91,1.5,r*(i%5 ? .014 : .045))
        }
    }
}
