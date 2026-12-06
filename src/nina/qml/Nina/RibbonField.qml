import QtQuick

// Nina's signature "Lumen Ribbons" visualization (design spec, section 3).
//
// Tapered translucent ribbons follow woven Lissajous-style paths and are drawn
// in layered passes (haze, body, edge, core) with additive blending. State
// presets are blended continuously, so every state change is a smooth morph.
//
// This Canvas implementation is the portable v1. The performance-optimal path
// (a single ShaderEffect fragment shader fed with the same uniforms) is
// described in docs/ui-architecture.md.
Canvas {
    id: cv
    property string vizState: "idle"
    property real level: 0
    property bool muted: false
    property bool running: true
    property bool reduceMotion: false
    property int segments: 64        // lower for weaker GPUs
    property int fps: 30

    renderTarget: Canvas.FramebufferObject
    renderStrategy: Canvas.Cooperative

    readonly property int maxRibbons: 12
    property real t: 1.3
    property var seeds: []
    property var dust: []

    readonly property var presets: ({
        "idle":         { n: 7,  a: 1, b: 2,   Rx: 0.50, Ry: 0.26, k: 0,    rot: -0.16, w: 30, amp: 0,   viol: 0.38, al: 0.85, wob: 0.10, desat: 0,    rose: 0 },
        "listening":    { n: 10, a: 1, b: 1.5, Rx: 0.92, Ry: 0.18, k: 0.85, rot: 0,     w: 24, amp: 0.8, viol: 0.30, al: 0.95, wob: 0.07, desat: 0,    rose: 0 },
        "thinking":     { n: 9,  a: 2, b: 3,   Rx: 0.30, Ry: 0.14, k: 0,    rot: 1.683, w: 24, amp: 0,   viol: 0.60, al: 0.90, wob: 0.20, desat: 0,    rose: 0 },
        "speaking":     { n: 10, a: 1, b: 2,   Rx: 0.78, Ry: 0.22, k: 0.5,  rot: -0.06, w: 30, amp: 0.55, viol: 0.50, al: 0.95, wob: 0.12, desat: 0,    rose: 0 },
        "error":        { n: 8,  a: 1, b: 2,   Rx: 0.50, Ry: 0.26, k: 0,    rot: -0.16, w: 26, amp: 0,   viol: 0.30, al: 0.80, wob: 0.30, desat: 0,    rose: 1 },
        "disconnected": { n: 5,  a: 1, b: 2,   Rx: 0.46, Ry: 0.18, k: 0.3,  rot: -0.10, w: 7,  amp: 0,   viol: 0,    al: 0.35, wob: 0.04, desat: 1,    rose: 0 },
        "initializing": { n: 5,  a: 1, b: 2,   Rx: 0.42, Ry: 0.22, k: 0,    rot: -0.16, w: 20, amp: 0,   viol: 0.30, al: 0.60, wob: 0.10, desat: 0,    rose: 0 }
    })
    property var cur: Object.assign({}, presets["idle"])

    function target() {
        var p = Object.assign({}, presets[vizState] || presets["idle"])
        if (muted) { p.desat = 0.85; p.al *= 0.55 }
        return p
    }

    function makeSeeds() {
        var s = 20260101
        function r() { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296 }
        var a = []
        for (var i = 0; i < maxRibbons; i++)
            a.push({ px: 0.4 + r() * 1.5, py: 0.2 + r() * 2.2, p3: r() * 2, p2: r() * 2, pw: r() * 6.28,
                     sp: 0.35 + r() * 0.5, sx: 0.72 + r() * 0.42, sy: 0.55 + r() * 0.65, wm: 0.55 + r() * 0.9,
                     al: 0.55 + r() * 0.45, tv: r(), mix: r(), aw: r() * 6.28 })
        seeds = a
        var d = []
        for (var j = 0; j < 70; j++)
            d.push({ rib: Math.floor(r() * maxRibbons), u: r(), gx: (r() + r() + r() - 1.5), gy: (r() + r() + r() - 1.5),
                     rad: r() < 0.15 ? 2.4 : (r() < 0.5 ? 1.4 : 0.9), a: 0.25 + r() * 0.6, ph: r() * 6.28 })
        dust = d
    }

    function advance(dt) {
        t += dt * (reduceMotion ? 0.3 : 1)
        var tg = target()
        var k = 1 - Math.exp(-dt / 0.18)
        var c = cur
        for (var key in tg) c[key] += (tg[key] - c[key]) * k
        cur = c
    }

    function lerpc(a, b, m) { return [a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, a[2] + (b[2] - a[2]) * m] }
    function ribbonColor(r, u, core) {
        var m = Math.max(0, Math.min(1, (cur.viol - r.tv) * 3 + 0.25 * Math.sin(u * 5 + r.mix * 6)))
        var c = lerpc([47, 224, 245], [154, 134, 255], m)
        c = lerpc(c, [132, 146, 170], cur.desat)
        c = lerpc(c, [255, 120, 130], cur.rose)
        c = lerpc(c, [225, 250, 255], core)
        return c
    }

    onPaint: {
        var ctx = getContext("2d")
        ctx.setTransform(1, 0, 0, 1, 0, 0)
        ctx.clearRect(0, 0, width, height)
        if (seeds.length === 0) makeSeeds()
        var H = height, W = width, sc = H / 560
        var cx = W / 2, cy = H / 2
        var Rx = Math.min(cur.Rx * H, W * 0.47), Ry = cur.Ry * H
        var ampEff = cur.amp * (0.2 + 0.8 * level)
        var N = segments
        var cr = Math.cos(cur.rot), sr = Math.sin(cur.rot)
        var ribs = []
        var sx = 0, sy = 0, cnt = 0

        for (var i = 0; i < maxRibbons; i++) {
            var act = Math.max(0, Math.min(1, cur.n - i))
            if (act < 0.02) continue
            var r = seeds[i], pts = []
            for (var j = 0; j <= N; j++) {
                var u = j / N, th = u * 6.2832
                var x = (1 - cur.k) * (Math.sin(cur.a * th + r.px + t * r.sp) + 0.22 * Math.sin(3 * th + r.p3 + t * 0.7)) * r.sx + cur.k * (2 * u - 1) * 1.04
                var y = (Math.sin(cur.b * th + r.py + t * r.sp * 0.8) + 0.2 * Math.sin(2 * th + r.p2 + t * 0.5)) * r.sy
                y += Math.sin(u * 4 + r.aw + t) * cur.wob
                var env = Math.pow(Math.sin(Math.PI * u), 1.2)
                var ph = r.aw * 0.15 + t * 2
                y += ampEff * env * (0.6 * Math.sin(u * 21 + ph) + 0.35 * Math.sin(u * 34 + ph * 1.7) + 0.3 * Math.sin(u * 9 + ph * 0.6)) * 1.1 * (0.7 + 0.3 * r.sy)
                x *= Rx; y *= Ry
                var px = x * cr - y * sr, py = x * sr + y * cr
                var w = cur.w * sc * r.wm * Math.pow(Math.sin(Math.PI * u), 0.9) * (0.62 + 0.38 * Math.sin(3 * th + r.pw + t))
                pts.push([px, py, w, u])
                sx += px; sy += py; cnt++
            }
            ribs.push({ r: r, pts: pts, act: act })
        }
        // keep the figure centred as shapes morph
        var ox = cx - sx / Math.max(1, cnt), oy = cy - sy / Math.max(1, cnt)

        ctx.globalCompositeOperation = "lighter"
        ctx.lineCap = "round"

        // volumetric glow
        var gr = Math.min(Math.max(Rx, Ry) * 1.1, H * 0.5, W * 0.5)
        var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, gr)
        g.addColorStop(0, "rgba(47,224,245," + (0.07 * cur.al) + ")")
        g.addColorStop(0.6, "rgba(154,134,255," + (0.04 * cur.al) + ")")
        g.addColorStop(1, "rgba(0,0,0,0)")
        ctx.fillStyle = g
        ctx.fillRect(0, 0, W, H)

        var passes = [ [4.2, 0.048, 0], [2.2, 0.09, 0.02], [1.0, 0.16, 0.08], [0.14, 0.42, 0.30] ]
        for (var pi = 0; pi < passes.length; pi++) {
            var pw = passes[pi][0], pa = passes[pi][1], pc = passes[pi][2]
            ctx.lineCap = pi === 3 ? "round" : "butt"
            for (var ri = 0; ri < ribs.length; ri++) {
                var rb = ribs[ri], P = rb.pts
                for (var q = 0; q < P.length - 1; q++) {
                    var wq = P[q][2] * pw
                    if (wq < 0.35) continue
                    var fade = Math.pow(Math.sin(Math.PI * P[q][3]), 0.7)
                    var col = ribbonColor(rb.r, P[q][3], pc)
                    var al = Math.min(1, pa * cur.al * rb.r.al * rb.act * (0.35 + 0.65 * fade))
                    ctx.strokeStyle = "rgba(" + Math.round(col[0]) + "," + Math.round(col[1]) + "," + Math.round(col[2]) + "," + al.toFixed(3) + ")"
                    ctx.lineWidth = wq
                    ctx.beginPath()
                    ctx.moveTo(P[q][0] + ox, P[q][1] + oy)
                    ctx.lineTo(P[q + 1][0] + ox, P[q + 1][1] + oy)
                    ctx.stroke()
                }
            }
        }
        // drifting particles
        if (!reduceMotion && ribs.length > 0) {
            for (var di = 0; di < dust.length; di++) {
                var d = dust[di]
                var rbn = ribs[d.rib % ribs.length], p = rbn.pts[Math.floor(d.u * N)]
                var spread = 0.3 * H
                var dx = d.gx * spread * 1.2 + Math.sin(t * 0.4 + d.ph) * 8
                var dy = d.gy * spread * 0.9 + Math.cos(t * 0.35 + d.ph) * 6
                var a = d.a * Math.max(0, 1 - Math.hypot(d.gx, d.gy) * 0.7) * cur.al
                var c2 = ribbonColor(rbn.r, p[3], 0.5)
                ctx.fillStyle = "rgba(" + Math.round(c2[0]) + "," + Math.round(c2[1]) + "," + Math.round(c2[2]) + "," + a.toFixed(3) + ")"
                ctx.beginPath()
                ctx.arc(p[0] + ox + dx, p[1] + oy + dy, d.rad * Math.max(0.8, sc), 0, 6.2832)
                ctx.fill()
            }
        }
        ctx.globalCompositeOperation = "source-over"
    }

    Timer {
        interval: Math.round(1000 / cv.fps)
        running: cv.running && cv.visible && cv.width > 0
        repeat: true
        onTriggered: { cv.advance(interval / 1000); cv.requestPaint() }
    }
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    Component.onCompleted: { makeSeeds(); requestPaint() }
    Accessible.role: Accessible.Graphic
    Accessible.name: "Nina is " + vizState
}
