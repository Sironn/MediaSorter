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
            return "transparent"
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

    background: Rectangle {
        radius: root.radius
        color: root.bg
        border.width: root.edge === "transparent" ? 0 : 1
        border.color: root.edge
        Behavior on color { ColorAnimation { duration: 110 } }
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
        if (!enabled) {
            tipTimer.stop()
            tipBubble.close()
        }
    }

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
