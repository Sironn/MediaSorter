import QtQuick
import QtQuick.Controls
import "../theme.js" as Theme

Button {
    id: root

    property string iconName: ""
    property string variant: "secondary"
    property int fontPx: 13
    property int radius: 6
    property int horizPad: 14
    property real iconSize: 16
    property bool strong: false
    property string tip: ""
    property string tipKey: ""
    property bool tipBelow: false

    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    implicitHeight: 38
    leftPadding: horizPad
    rightPadding: horizPad
    topPadding: 0
    bottomPadding: 0
    implicitWidth: Math.ceil(contentRow.implicitWidth + leftPadding + rightPadding)

    readonly property color bg: {
        if (!enabled) {
            if (variant === "primary" || variant === "danger" || variant === "dark") return "#DFE4DF"
            if (variant === "secondary") return Theme.surface
            // Transparent variants keep their resting RGB at alpha 0 so enabling
            // never fades through dark smoke.
            if (variant === "quietDanger") return Qt.rgba(0.965, 0.886, 0.855, 0.0)
            if (variant === "onDark") return Qt.rgba(1, 1, 1, 0.0)
            return Qt.rgba(0.07, 0.09, 0.1, 0.0)
        }
        if (variant === "primary") return down ? Theme.cobaltDeep : (hovered ? "#1E45C4" : Theme.cobalt)
        if (variant === "danger") return down ? Theme.dangerDeep : (hovered ? "#AD3D27" : Theme.danger)
        if (variant === "dark") return down ? "#080A0B" : (hovered ? "#222C31" : Theme.stage)
        if (variant === "secondary") return down ? "#E8ECE7" : (hovered ? Theme.surfaceHigh : Theme.surfaceHigh)
        if (variant === "ghost") return down ? Qt.rgba(0.07, 0.09, 0.1, 0.13)
               : (hovered ? Qt.rgba(0.07, 0.09, 0.1, 0.07) : Qt.rgba(0.07, 0.09, 0.1, 0.0))
        if (variant === "quietDanger") return down ? Qt.rgba(0.929, 0.831, 0.796, 1.0)
               : (hovered ? Qt.rgba(0.965, 0.886, 0.855, 1.0) : Qt.rgba(0.965, 0.886, 0.855, 0.0))
        if (variant === "onDark") return down ? Qt.rgba(1, 1, 1, 0.2)
               : (hovered ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.0))
        return "transparent"
    }
    readonly property color fg: {
        if (!enabled) return "#96A19F"
        if (variant === "primary" || variant === "danger" || variant === "dark" || variant === "onDark") return Theme.cream
        if (variant === "quietDanger") return hovered || down ? Theme.dangerDeep : Theme.inkSoft
        if (variant === "ghost") return hovered || down ? Theme.ink : Theme.inkSoft
        return Theme.ink
    }
    readonly property color edge: {
        if (!enabled) return variant === "secondary" ? "#D9DED8" : "transparent"
        if (variant === "secondary") return hovered || down ? Theme.lineStrong : Theme.line
        return "transparent"
    }

    // Keep live consumers of bg/edge so their bindings re-evaluate even though
    // bgRect.color is assigned imperatively (manual assignment breaks bindings).
    property color bgWatch: bg
    property color edgeWatch: edge

    function fadeColors() {
        bgColorAnim.stop()
        edgeColorAnim.stop()
        bgColorAnim.to = bg
        edgeColorAnim.to = edge
        bgColorAnim.start()
        edgeColorAnim.start()
    }

    function snapColors() {
        bgColorAnim.stop()
        edgeColorAnim.stop()
        bgRect.color = bg
        bgRect.border.color = edge
    }

    function stateChangedSnap() {
        // enabled/variant notify handlers run before bg re-evaluates; run after
        // the binding pass (still before the next frame is drawn) and snap.
        Qt.callLater(snapColors)
    }

    onBgWatchChanged: fadeColors()
    onEdgeWatchChanged: fadeColors()

    ColorAnimation { id: bgColorAnim; target: bgRect; property: "color"; duration: 110 }
    ColorAnimation { id: edgeColorAnim; target: bgRect; property: "border.color"; duration: 110 }

    background: Rectangle {
        id: bgRect
        radius: root.radius
        border.width: root.edge === "transparent" ? 0 : 1
    }

    contentItem: Item {
        implicitWidth: contentRow.implicitWidth
        implicitHeight: contentRow.implicitHeight
        Row {
            id: contentRow
            anchors.centerIn: parent
            spacing: root.iconName !== "" ? 7 : 0
            Icon {
                visible: root.iconName !== ""
                name: root.iconName
                size: root.iconSize
                color: root.fg
                weight: 1.9
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: root.text
                color: root.fg
                font.pixelSize: root.fontPx
                font.weight: root.strong ? Font.DemiBold : Font.Medium
                anchors.verticalCenter: parent.verticalCenter
                elide: Text.ElideRight
            }
        }
    }

    HoverHandler {
        cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
    }

    Component.onCompleted: snapColors()

    onHoveredChanged: {
        if (hovered && tip !== "") tipTimer.restart()
        else {
            tipTimer.stop()
            tipBubble.close()
        }
    }
    onDownChanged: {
        if (down) {
            tipTimer.stop()
            tipBubble.close()
        }
    }
    onEnabledChanged: {
        stateChangedSnap()
        if (!enabled) {
            tipTimer.stop()
            tipBubble.close()
        }
    }
    onVariantChanged: stateChangedSnap()

    Timer {
        id: tipTimer
        interval: 420
        repeat: false
        onTriggered: {
            if (root.hovered && root.tip !== "") {
                tipBubble.showFor(root, root.tip, root.tipKey, root.tipBelow)
            }
        }
    }

    TipBubble {
        id: tipBubble
        owner: root
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: -3
        radius: root.radius + 3
        color: "transparent"
        border.color: Theme.cobalt
        border.width: 2
        visible: root.visualFocus && root.enabled
        z: 5
    }
}
